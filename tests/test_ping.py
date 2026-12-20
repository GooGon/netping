import asyncio
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import AsyncMock, Mock, patch

from netping.config import Config
from netping.models import PingStatus as S
from netping.ping import parse_ping, ping_once, ProbeCancelled


def fixture(name):
    return (Path(__file__).parent / "fixtures" / f"{name}.txt").read_text()


HOST = "example.org"
OK = fixture("ipv4")
LOSS = fixture("timeout")


class ParserTests(unittest.TestCase):
    def test_hostname_ipv4(self):
        r = parse_ping(HOST, OK, "", 0)
        self.assertEqual((r.target, r.resolved_ip, r.rtt_ms), (HOST, "192.0.2.1", 12.35))
        self.assertEqual(r.status, S.SUCCESS)
        self.assertTrue(r.sent and r.loss_eligible)
        self.assertIsNotNone(r.timestamp.tzinfo)
        self.assertIsInstance(r.monotonic_timestamp, float)
        self.assertIsNone(r.error)

    def test_integer_ipv6(self):
        r = parse_ping(HOST, fixture("ipv6"), "", 0)
        self.assertEqual((r.resolved_ip, r.rtt_ms), ("2001:db8::1", 19))

    def test_small_rtt(self):
        self.assertEqual(parse_ping(HOST, OK.replace("12.35 ms", "0.001 ms"), "", 0).rtt_ms, .001)

    def test_bound(self):
        r = parse_ping(HOST, OK.replace("=12.35", "<1"), "", 0)
        self.assertEqual((r.status, r.rtt_ms, r.rtt_upper_bound_ms), (S.SUCCESS, None, 1))
        self.assertTrue(r.loss_eligible)

    def test_loss(self):
        r = parse_ping(HOST, LOSS, "", 1)
        self.assertEqual(r.status, S.TIMEOUT)
        self.assertTrue(r.sent and r.loss_eligible)
        self.assertIsNone(r.rtt_ms)

    def test_deadline(self):
        for output, eligible in [(LOSS, True), ("PING example.org (192.0.2.1)", False), ("", False)]:
            with self.subTest(output=output):
                r = parse_ping(HOST, output, "", -9, expired=True)
                self.assertEqual((r.status, r.loss_eligible), (S.TIMEOUT, eligible))

    def test_no_evidence(self):
        r = parse_ping(HOST, "100% packet loss", "", 1)
        self.assertEqual(r.status, S.TIMEOUT)
        self.assertFalse(r.sent or r.loss_eligible)

    def test_remote(self):
        line = "From 192.0.2.2 icmp_seq=1 Destination Host Unreachable\n"
        r = parse_ping(HOST, line + LOSS, "", 1)
        self.assertEqual(r.status, S.UNREACHABLE)
        self.assertTrue(r.loss_eligible)
        self.assertIsNone(r.rtt_ms)

    def test_local_route(self):
        r = parse_ping(HOST, "", "ping: connect: Network is unreachable", 2)
        self.assertEqual(r.status, S.UNREACHABLE)
        self.assertFalse(r.sent or r.loss_eligible)

    def test_local_send_failure(self):
        r = parse_ping(HOST, LOSS, "ping: sendmsg: Invalid argument", 1)
        self.assertEqual(r.status, S.LOCAL_ERROR)
        self.assertFalse(r.loss_eligible)

    def test_send_denied_despite_counters(self):
        r = parse_ping(HOST, LOSS, "ping: sendmsg: Operation not permitted", 1)
        self.assertEqual(r.status, S.PERMISSION_ERROR)
        self.assertFalse(r.sent or r.loss_eligible)

    def test_dns(self):
        for reason in ("Name or service not known", "Temporary failure in name resolution"):
            r = parse_ping(HOST, "", f"ping: {HOST}: {reason}", 2)
            self.assertEqual(r.status, S.DNS_ERROR)
            self.assertFalse(r.loss_eligible)

    def test_permission_vs_sandbox(self):
        for reason in ("Permission denied", "Operation not permitted"):
            for confirmed in (False, True):
                r = parse_ping(HOST, "", reason, 2, sandbox_confirmed=confirmed)
                self.assertEqual(r.status, S.SANDBOX_ERROR if confirmed else S.PERMISSION_ERROR)
                self.assertFalse(r.loss_eligible)

    def test_empty_unknown_and_conflict(self):
        for output, code in [("", 0), ("", 1), ("unknown", 2), (OK, 1), (LOSS, 0),
                             (OK.replace("1 received", "0 received"), 0)]:
            with self.subTest(output=output, code=code):
                r = parse_ping(HOST, output, "", code)
                self.assertEqual(r.status, S.LOCAL_ERROR)
                self.assertFalse(r.loss_eligible)
                self.assertIsNone(r.rtt_ms)
                self.assertTrue(r.error)


class BackendTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.real_spawn = asyncio.create_subprocess_exec
        self.spawn = self.enterContext(patch("netping.ping.asyncio.create_subprocess_exec"))
        self.proc = Mock(returncode=0, communicate=AsyncMock(return_value=(OK.encode(), b"")))
        self.spawn.return_value = self.proc

    async def test_args_locale(self):
        before = os.environ.get("LC_ALL")
        for family in (0, 4, 6):
            cfg = Config(hosts=(HOST,), family=family, timeout=.75)
            r = await ping_once(HOST, cfg)
            self.assertEqual(r.status, S.SUCCESS)
            args, kw = self.spawn.await_args
            flag = [f"-{family}"] if family else []
            self.assertEqual(args, ("ping", "-n", "-c", "1", "-W", "0.75", *flag, "--", HOST))
            self.assertNotIn("shell", kw)
            self.assertEqual(kw["env"]["LC_ALL"], "C")
            self.assertEqual(kw["stdout"], asyncio.subprocess.PIPE)
            self.assertEqual(kw["stderr"], asyncio.subprocess.PIPE)
        self.assertEqual(os.environ.get("LC_ALL"), before)

    async def test_reject_injection(self):
        for target in ("-f", "--help", "x\ny", "x;id", "x -c 4", "$(id)", "x\x00"):
            with self.subTest(target=target), self.assertRaises(ValueError):
                await ping_once(target, Config())
        self.spawn.assert_not_awaited()

    async def test_spawn_errors(self):
        for exc, status in [(FileNotFoundError("ping"), S.LOCAL_ERROR),
                            (PermissionError("denied"), S.PERMISSION_ERROR),
                            (OSError("spawn"), S.LOCAL_ERROR)]:
            self.spawn.side_effect = exc
            r = await ping_once(HOST, Config())
            self.assertEqual((r.status, r.exit_code, r.error), (status, None, str(exc)))
            self.assertFalse(r.loss_eligible)

    async def test_read_failure(self):
        self.proc.communicate.side_effect = OSError("read failed")
        self.proc.wait = AsyncMock()
        r = await ping_once(HOST, Config())
        self.proc.wait.assert_awaited_once()
        self.assertEqual(r.status, S.LOCAL_ERROR)
        self.assertFalse(r.loss_eligible)

    async def test_stderr_bytes(self):
        self.proc.returncode = 2
        self.proc.communicate.return_value = (b"", b"\xff Operation not permitted")
        self.assertEqual((await ping_once(HOST, Config())).status, S.PERMISSION_ERROR)

    async def slow_child(self, *args, **kwargs):
        # Use a real Python process to test child reaping without sending packets.
        if args[-1] != HOST:
            return self.proc
        self.child = await self.real_spawn(sys.executable, "-IB", "-c",
                                           "import time; time.sleep(30)", **kwargs)
        self.started.set()
        return self.child

    async def start_slow(self):
        self.started = asyncio.Event()
        self.spawn.side_effect = self.slow_child
        task = asyncio.create_task(ping_once(HOST, Config(timeout=.25)))
        await asyncio.wait_for(self.started.wait(), 3)
        return task

    async def test_cancel_reaps_child(self):
        task = await self.start_slow()
        task.cancel()
        with self.assertRaises(ProbeCancelled) as ctx:
            await task
        self.assertTrue(task.cancelled())
        self.assertEqual(ctx.exception.result.status, S.CANCELLED)
        self.assertFalse(ctx.exception.result.loss_eligible)
        self.assertIsNotNone(self.child.returncode)

    async def test_timeout_independent_and_reaped(self):
        task = await self.start_slow()
        self.assertEqual((await ping_once("192.0.2.1", Config())).status, S.SUCCESS)
        self.assertFalse(task.done())
        r = await task
        self.assertEqual(r.status, S.TIMEOUT)
        self.assertFalse(r.loss_eligible)
        self.assertEqual(r.exit_code, self.child.returncode)
        self.assertIsNotNone(self.child.returncode)
