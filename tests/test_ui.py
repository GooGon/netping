import asyncio
import curses
import unittest
from unittest.mock import patch

from netping.__main__ import main
from netping.config import Config
from netping.models import PingResult, PingStatus as S
from netping.monitor import Monitor
from netping.ui.screen import _colors, dashboard, summary


class Window:
    def __init__(self, keys):
        self.keys = iter(keys)
        self.size = (8, 117)
        self.lines = {}
        self.frames = []

    def getch(self):
        self.frames.append(dict(self.lines))
        key = next(self.keys)
        if isinstance(key, tuple):
            self.size = key
            return curses.KEY_RESIZE
        if isinstance(key, Exception):
            raise key
        return ord(key) if isinstance(key, str) else key

    def getmaxyx(self):
        return self.size

    def erase(self):
        self.lines.clear()

    def move(self, y, x):
        assert 0 <= y < self.size[0] and 0 <= x < self.size[1]

    def addstr(self, y, x, text, attr):
        self.move(y, x)
        assert x + len(text) < self.size[1]
        self.lines[y] = text

    def chgat(self, y, x, length, attr):
        self.move(y, x)
        assert x + length < self.size[1]

    def nodelay(self, enabled):
        assert enabled

    keypad = nodelay

    def clrtoeol(self):
        pass

    def noutrefresh(self):
        pass


class DashboardTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.cfg = Config(hosts=("a.example",), no_color=True)
        self.monitor = Monitor(self.cfg)
        self.real_sleep = asyncio.sleep
        self.update = self.enterContext(patch("netping.ui.screen.curses.doupdate"))
        self.enterContext(patch("netping.ui.screen.curses.curs_set"))
        self.enterContext(patch("netping.ui.screen.Monitor", return_value=self.monitor))
        self.enterContext(patch("netping.monitor.ping_once", side_effect=self.probe))
        self.enterContext(patch("netping.ui.screen.asyncio.sleep", side_effect=self.tick))

    async def probe(self, host, config):
        await asyncio.Event().wait()

    async def tick(self, delay):
        self.assertAlmostEqual(delay, .2)
        stats = self.monitor._stats[self.cfg.hosts[0]]
        stats.update(PingResult(self.cfg.hosts[0], S.SUCCESS, sent=True,
                                rtt_ms=10 + len(stats.history)))
        await self.real_sleep(0)

    async def test_pause_view_reset_resume_and_live_summary(self):
        window = Window([-1, "p", -1, "V", "r", "P", "v", "Q"])
        result = await dashboard(window, self.cfg)
        frames = window.frames
        self.assertIn("PAUSED", frames[2][0])
        self.assertEqual(frames[2][3], frames[3][3])
        self.assertIn("LOSS60", frames[4][2])
        self.assertIn("UNKNOWN", frames[5][3])
        self.assertIn("PAUSED", frames[5][0])
        self.assertIn("LIVE", frames[6][0])
        self.assertIn("JITTER", frames[7][2])
        self.assertEqual(result.targets[0].received_count, 3)
        self.assertIn("RX 3/3", summary(result))
        self.assertFalse(self.monitor._tasks)

    async def test_resize_and_exit_paused(self):
        window = Window(["P", (7, 99), (8, 100), (8, 120), (8, 117), "q"])
        result = await dashboard(window, self.cfg)
        self.assertIn("100x8", window.frames[2][0])
        for frame in window.frames[3:]:
            self.assertEqual(len(frame), 8)
            self.assertIn("PAUSED", frame[0])
        self.assertEqual(result.targets[0].received_count, 5)

    async def test_no_repaint_while_paused(self):
        await dashboard(Window(["p", -1, -1, -1, 3]), self.cfg)
        self.update.assert_called_once()

    async def test_exception_cleanup(self):
        with self.assertRaises(RuntimeError):
            await dashboard(Window([-1, RuntimeError()]), self.cfg)
        self.assertFalse(self.monitor._tasks)

    async def test_cancel_returns_summary(self):
        with patch("netping.ui.screen.asyncio.sleep", side_effect=asyncio.CancelledError):
            view = await dashboard(Window([-1]), self.cfg)
        self.assertIn("Session summary", summary(view))
        self.assertFalse(self.monitor._tasks)


class TerminalTests(unittest.TestCase):
    def test_color_fallback(self):
        with patch("netping.ui.screen.curses") as api:
            api.error = curses.error
            self.assertEqual(_colors(True), {})
            api.has_colors.assert_not_called()
            api.has_colors.return_value = True
            api.use_default_colors.side_effect = curses.error
            self.assertEqual(_colors(False), {})
            api.init_pair.assert_not_called()
            api.use_default_colors.side_effect = None
            self.assertIn("ONLINE", _colors(False))
            self.assertTrue(all(call.args[2] == -1 for call in api.init_pair.call_args_list))

    def test_interactive_entry(self):
        with patch("netping.__main__.sys") as system, patch("netping.__main__.parse_args",
                return_value=Config()) as parse, patch("netping.__main__.run",
                return_value="summary") as run, patch("builtins.print") as output:
            system.stdin.isatty.return_value = system.stdout.isatty.return_value = True
            self.assertEqual(main(), 0)
            run.assert_called_once_with(parse.return_value)
            output.assert_called_once_with("summary")
