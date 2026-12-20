import asyncio
import unittest
from unittest.mock import AsyncMock, Mock, patch

from netping.gateway import Gateway, _best_route, _proc_route, detect_gateway


class GatewayTests(unittest.IsolatedAsyncioTestCase):
    def test_metrics(self):
        routes = """default via 192.0.2.1 dev test0 metric 50
default via 192.0.2.2 dev test1 metric 4
default via 192.0.2.3 dev test2 linkdown
default via invalid dev test3
default dev test4
default via 192.0.2.4 dev test5 metric"""
        self.assertEqual(_best_route(routes, 4), Gateway("192.0.2.2", "test1"))
        self.assertIsNone(_best_route(routes, 6))

    def test_proc(self):
        rows = """a 00000000 010200C0 0003 0 0 20 00000000
b 00000000 020200C0 0003 0 0 10 00000000
c 00000000 030200C0 0001 0 0 0 00000000
d 00000000 040200C0 0203 0 0 0 00000000"""
        self.assertEqual(_proc_route(rows), Gateway("192.0.2.2", "b"))
        self.assertIsNone(_proc_route("header only"))

    async def test_auto_ipv6_scope(self):
        with patch("netping.gateway._read_routes", side_effect=[
                "", "default via fe80::1 dev test0 metric 1"]) as read:
            self.assertEqual(await detect_gateway(), Gateway("fe80::1%test0", "test0"))
            self.assertEqual([c.args for c in read.await_args_list], [(4,), (6,)])

    async def test_fallback(self):
        with patch("netping.gateway._read_routes", side_effect=FileNotFoundError), \
                patch("netping.gateway.Path.read_text") as read:
            read.return_value = "a 00000000 010200C0 0003 0 0 20 00000000"
            self.assertEqual(await detect_gateway(4), Gateway("192.0.2.1", "a"))
            read.side_effect = PermissionError
            self.assertIsNone(await detect_gateway())
            self.assertIsNone(await detect_gateway(6))
            self.assertEqual(read.call_count, 2)

    async def test_cancel_query(self):
        started = asyncio.Event()
        done = asyncio.Event()

        async def communicate():
            started.set()
            await done.wait()
            return b"", None

        proc = Mock(returncode=None, communicate=communicate, wait=AsyncMock())
        proc.kill.side_effect = done.set
        with patch("netping.gateway.asyncio.create_subprocess_exec", return_value=proc):
            task = asyncio.create_task(detect_gateway(4))
            await asyncio.wait_for(started.wait(), 1)
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
        proc.kill.assert_called_once()
        proc.wait.assert_awaited_once()
