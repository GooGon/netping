import curses
import unittest
from unittest.mock import Mock, patch

from netping.gateway import Gateway
from netping.ui.screen import _colors, _draw
from netping.cli import parse_args
from netping.config import Config
from netping.models import PingResult, PingStatus as S
from netping.monitor import Monitor
from netping.ui.graph import sparkline, supports_braille
from netping.ui.layout import layout


class GraphTests(unittest.TestCase):
    def test_markers(self):
        samples = [PingResult("a", s, sent=sent) for s, sent in (
            (S.TIMEOUT, True), (S.TIMEOUT, False), (S.UNREACHABLE, True),
            (S.UNREACHABLE, False), (S.DNS_ERROR, False), (S.CANCELLED, False))]
        samples.append(PingResult("a", S.SUCCESS, rtt_upper_bound_ms=1))
        self.assertEqual(sparkline(samples, 8, 50, False), " TtX!!?<")
        self.assertEqual(sparkline(samples, 3, 50, True), "!?<")

    def test_scale(self):
        samples = [PingResult("a", S.SUCCESS, rtt_ms=n) for n in (0, 50, 100, 500)]
        self.assertEqual(sparkline(samples, 4, 100, False), "⣀⣶⣿⣿")
        self.assertEqual(sparkline(samples, 4, 100, True), ".+@@")
        self.assertFalse(supports_braille("ascii"))
        self.assertTrue(supports_braille("utf-8"))
        self.assertEqual(parse_args(["--scale", "50"]).scale, 50)
        with self.assertRaises(ValueError):
            Config(scale=0)

    def test_default_scale_and_override(self):
        self.assertEqual(Config().scale, 200)
        for args, expected in (([], 200), (["--scale", "100"], 100)):
            cfg = parse_args(args)
            self.assertEqual(cfg.scale, expected)
            header = layout(Monitor(cfg).snapshot(), cfg, 8, 117, 0)[0]
            self.assertIn(f"Scale 0-{expected}ms", header.text)

    def test_layout(self):
        for width in (100, 117, 120):
            for ascii_only in (True, False):
                cfg = Config(ascii=ascii_only)
                view = Monitor(cfg).snapshot()
                samples = {t.target: (PingResult(t.target, S.SUCCESS, rtt_ms=100),) * 60
                           for t in view.targets}
                rows = layout(view, cfg, 8, width, 2, histories=samples)
                self.assertEqual(len(rows), 8)
                self.assertTrue(all(len(row.text) < width for row in rows))
                for row in rows[4:6]:
                    self.assertTrue(row.text.endswith(("+" if ascii_only else "⣶") * 10))

    def test_vertical_bars_at_200_ms(self):
        samples = [PingResult("a", S.SUCCESS, rtt_ms=n) for n in (0, 49, 50, 100, 150, 200)]
        line = sparkline(samples, 6, 200, False)
        self.assertEqual(line, "⣀⣀⣤⣶⣿⣿")

    def test_per_sample_colors(self):
        cfg = Config(scale=200)
        monitor = Monitor(cfg)
        monitor._set_route(Gateway("192.0.2.1", "test0"))
        view = monitor.snapshot()
        histories = {s.target: (
            PingResult(s.target, S.SUCCESS, rtt_ms=159.9),
            PingResult(s.target, S.SUCCESS, rtt_ms=160),
            PingResult(s.target, S.TIMEOUT, sent=True),
            PingResult(s.target, S.TIMEOUT),
            PingResult(s.target, S.UNREACHABLE, sent=True),
            PingResult(s.target, S.LOCAL_ERROR, sent=True),
            PingResult(s.target, S.SUCCESS, rtt_upper_bound_ms=200),
        ) for s in view.targets}
        with patch("netping.ui.screen.curses") as api:
            api.A_BOLD = 256
            api.color_pair.side_effect = lambda pair: pair
            api.COLOR_YELLOW = curses.COLOR_YELLOW
            api.COLOR_RED = curses.COLOR_RED
            colors = _colors(False)
            api.init_pair.assert_any_call(2, curses.COLOR_YELLOW, -1)
            api.init_pair.assert_any_call(3, curses.COLOR_RED, -1)
            for width in (100, 117, 120):
                for ascii_only in (False, True):
                    rows = layout(view, cfg, 8, width, 1, histories=histories,
                                  ascii_only=ascii_only)
                    screen = Mock()
                    _draw(screen, rows, [], colors)
                    for y in range(3, 6):
                        self.assertEqual(len(rows[y].text), width - 1)
                        self.assertTrue(rows[y].text.endswith("TtX!<"))
                        self.assertEqual(rows[y].graph_styles, ("", "HIGH", "LOSS", "", "LOSS", "", ""))
                        for offset, pair in ((1, 2), (2, 3), (4, 3)):
                            screen.chgat.assert_any_call(y, width - 8 + offset, 1, pair)
                    self.assertEqual(screen.chgat.call_count, 12)
                    mono = Mock()
                    _draw(mono, rows, [], _colors(True))
                    self.assertEqual(mono.chgat.call_count, 3)
            detail = layout(view, cfg, 8, 117, 1, detail=True, histories=histories)
            self.assertTrue(all(not r.graph_styles for r in detail))

    def test_color_change_with_identical_bar(self):
        cfg = Config()
        view = Monitor(cfg).snapshot()
        def frame(ms):
            history = {t.target: (PingResult(t.target, S.SUCCESS, rtt_ms=ms),)
                       for t in view.targets}
            return layout(view, cfg, 8, 117, 1, histories=history)[4]
        self.assertEqual(frame(159).text, frame(160).text)
        self.assertNotEqual(frame(159), frame(160))
