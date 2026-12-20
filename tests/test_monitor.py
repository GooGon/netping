import asyncio
import unittest
from unittest.mock import patch

from netping.config import Config
from netping.gateway import Gateway
from netping.models import PingResult, PingStatus as S
from netping.monitor import Monitor

ROUTE = Gateway("192.0.2.1", "test0")


def success(host):
    return PingResult(host, S.SUCCESS, sent=True, rtt_ms=10)


class MonitorTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.detect = self.enterContext(patch("netping.monitor.detect_gateway", return_value=ROUTE))
        self.ping = self.enterContext(patch("netping.monitor.ping_once"))

    async def test_defaults_and_shutdown(self):
        running = set()
        ready = asyncio.Event()

        async def block(host, config):
            running.add(host)
            if len(running) == 3:
                ready.set()
            try:
                await asyncio.Event().wait()
            finally:
                running.remove(host)

        self.ping.side_effect = block
        async with Monitor(Config()) as monitor:
            await asyncio.wait_for(ready.wait(), 1)
            self.assertEqual(running, {ROUTE.address, *Config().hosts})
            self.assertEqual(monitor.snapshot().gateway, ROUTE)
        self.assertFalse(running)

    async def test_manual_and_duplicates(self):
        host = ROUTE.address
        cfg = Config(hosts=(host, host), gateway_ip=host)
        self.ping.return_value = success(host)
        async with Monitor(cfg) as monitor:
            await asyncio.sleep(0)
            self.assertEqual(len(monitor.snapshot().targets), 1)
            self.assertEqual(monitor.history(host), (self.ping.return_value,))
            monitor.reset()
            self.assertEqual(monitor.history(host), ())
            self.assertEqual(monitor.snapshot().targets[0].eligible_count, 0)
        self.detect.assert_not_called()
        self.ping.assert_awaited_once_with(host, cfg)

    async def test_slow_target_and_no_overlap(self):
        release = asyncio.Event()
        fast = asyncio.Event()
        slow_done = asyncio.Event()
        calls = {"slow.example": 0, "fast.example": 0}

        async def probe(host, config):
            calls[host] += 1
            if host == "slow.example":
                await release.wait()
                slow_done.set()
                return PingResult(host, S.TIMEOUT, sent=True)
            if calls[host] == 3:
                fast.set()
            return success(host)

        self.ping.side_effect = probe
        async with Monitor(Config(hosts=tuple(calls), interval=.005)) as monitor:
            await asyncio.wait_for(fast.wait(), 1)
            self.assertEqual(calls["slow.example"], 1)
            release.set()
            await asyncio.wait_for(slow_done.wait(), 1)
            slow, quick = monitor.snapshot().targets
            self.assertEqual(slow.lost_count, 1)
            self.assertGreaterEqual(quick.received_count, 3)
            self.assertEqual(quick.session_loss_pct, 0)

    async def test_local_exception(self):
        host = "a.example"
        seen = asyncio.Event()

        async def probe(target, config):
            if self.ping.await_count == 1:
                return success(target)
            seen.set()
            raise OSError()

        self.ping.side_effect = probe
        async with Monitor(Config(hosts=(host,), interval=.005)) as monitor:
            await asyncio.wait_for(seen.wait(), 1)
            s = monitor.snapshot().targets[0]
            self.assertEqual((s.last_status, s.eligible_count, s.session_loss_pct),
                             (S.LOCAL_ERROR, 1, 0))
            self.assertEqual(s.avg_rtt_ms, 10)

    async def test_route_change_and_waiting(self):
        self.enterContext(patch("netping.monitor._ROUTE_INTERVAL", .005))
        routes = asyncio.Queue()

        async def detect(family):
            item = await routes.get()
            if isinstance(item, Exception):
                raise item
            return item

        self.detect.side_effect = detect
        changes = asyncio.Queue()

        async def probe(host, config):
            changes.put_nowait(host)
            return success(host)

        self.ping.side_effect = probe
        routes.put_nowait(OSError())
        async with Monitor(Config()) as monitor:
            for _ in range(2):
                await asyncio.wait_for(changes.get(), 1)
            self.assertTrue(monitor.snapshot().waiting)
            for route in (ROUTE, Gateway(ROUTE.address, "test1"), Gateway("192.0.2.2", "test1")):
                routes.put_nowait(route)
                self.assertEqual(await asyncio.wait_for(changes.get(), 1), route.address)
                snap = monitor.snapshot()
                self.assertFalse(snap.waiting)
                self.assertEqual(snap.gateway, route)
                self.assertEqual(snap.targets[0].received_count, 1)
            routes.put_nowait(None)
            async with asyncio.timeout(1):
                while not monitor.snapshot().waiting:
                    await asyncio.sleep(.001)
            self.assertEqual(len(monitor.snapshot().targets), 2)

    async def test_reset_in_flight(self):
        started = asyncio.Event()
        release = asyncio.Event()
        done = asyncio.Event()

        async def probe(host, config):
            started.set()
            await release.wait()
            done.set()
            return success(host)

        self.ping.side_effect = probe
        async with Monitor(Config(hosts=("a.example",))) as monitor:
            await asyncio.wait_for(started.wait(), 1)
            monitor.reset()
            release.set()
            await asyncio.wait_for(done.wait(), 1)
            self.assertEqual(monitor.snapshot().targets[0].eligible_count, 0)

    async def test_schedule(self):
        async def stop(delay):
            raise asyncio.CancelledError

        self.ping.return_value = success("a.example")
        monitor = Monitor(Config(hosts=("a.example",), interval=2))
        for elapsed, expected in ((.25, 1.75), (5, 2)):
            with patch("netping.monitor.monotonic", side_effect=[0, elapsed]), \
                    patch("netping.monitor.asyncio.sleep", side_effect=stop) as sleep:
                with self.assertRaises(asyncio.CancelledError):
                    await monitor._worker("a.example")
                sleep.assert_awaited_once_with(expected)

    async def test_gateway_also_configured(self):
        cfg = Config(hosts=(ROUTE.address,), gateway=True)
        self.ping.return_value = success(ROUTE.address)
        async with Monitor(cfg) as monitor:
            await asyncio.sleep(0)
            await asyncio.sleep(0)
            self.assertEqual(monitor.snapshot().gateway, ROUTE)
            self.assertEqual(len(monitor.snapshot().targets), 1)
            self.ping.assert_awaited_once()

    async def test_reconnect_cancels_old_probe(self):
        self.enterContext(patch("netping.monitor._ROUTE_INTERVAL", .005))
        started = asyncio.Event()
        cancelled = asyncio.Event()
        recovered = asyncio.Event()
        new = Gateway(ROUTE.address, "test1")

        async def detect(family):
            if self.detect.await_count == 1:
                return ROUTE
            await started.wait()
            return new

        async def probe(host, config):
            if not started.is_set():
                started.set()
                try:
                    await asyncio.Event().wait()
                finally:
                    cancelled.set()
            recovered.set()
            return success(host)

        self.detect.side_effect = detect
        self.ping.side_effect = probe
        async with Monitor(Config(gateway=True)) as monitor:
            await asyncio.wait_for(recovered.wait(), 1)
            self.assertTrue(cancelled.is_set())
            self.assertEqual(monitor.snapshot().gateway, new)
            self.assertEqual(len(monitor.history(new.address)), 1)
