from dataclasses import replace
import unittest

from netping.config import Config
from netping.gateway import Gateway
from netping.models import PingResult, PingStatus as S
from netping.monitor import Monitor, MonitorSnapshot
from netping.stats import TargetStats
from netping.ui.layout import duration, layout, status


class LayoutTests(unittest.TestCase):
    def setUp(self):
        self.config = Config()
        self.view = Monitor(self.config).snapshot()

    def rows(self, width, **kwargs):
        return layout(self.view, self.config, 8, width, 12, **kwargs)

    def test_compact(self):
        for width in (100, 117, 120):
            for detail in (False, True):
                with self.subTest(width=width, detail=detail):
                    rows = self.rows(width, detail=detail)
                    self.assertEqual(len(rows), 8)
                    self.assertTrue(all(len(r.text) < width for r in rows))
                    self.assertIn("LIVE", rows[0].text)
                    self.assertIn("00:00:12", rows[0].text)
                    self.assertEqual([r.text.split()[0] for r in rows[3:6]],
                                     ["Gateway", "Cloudflare", "Google"])
                    self.assertEqual([r.status for r in rows[3:6]], ["WAITING", "UNKNOWN", "UNKNOWN"])
                    self.assertEqual(rows[1], rows[6])
                    self.assertIn("Q Quit", rows[7].text)
                    if detail:
                        self.assertIn("LOSS60", rows[2].text)
                        self.assertIn("LONGEST", rows[2].text)
                    else:
                        self.assertEqual(rows[2].text.split(),
                                         "TARGET STATUS NOW MIN AVG MAX JITTER LOSS OUT DOWNTIME".split())

    def test_stats_and_bound(self):
        host = "192.0.2.1"
        stats = TargetStats(host, self.config)
        for t, value in enumerate((10, 20, None)):
            stats.update(PingResult(host, S.SUCCESS, sent=True, rtt_ms=value,
                                    rtt_upper_bound_ms=1 if value is None else None,
                                    monotonic_timestamp=t))
        self.view = MonitorSnapshot(Gateway(host, "test0"), False,
                                    (stats.snapshot(2), *self.view.targets))
        self.assertEqual(self.rows(100)[3].text.split(),
                         "Gateway ONLINE <1 10 15 20 10 0.0% 0 00:00:00".split())
        self.assertEqual(self.rows(100, detail=True)[3].text.split(),
                         "Gateway ONLINE 3 3 0 0.0% 00:00:00 00:00:00".split())

    def test_status(self):
        sample = self.view.targets[0]
        for probe, expected in ((S.TIMEOUT, "TIMEOUT"), (S.UNREACHABLE, "UNREACHABLE"),
                                (S.LOCAL_ERROR, "LOCAL_ERROR"), (S.DNS_ERROR, "DNS_ERROR"),
                                (S.PERMISSION_ERROR, "PERM_ERROR"), (S.SANDBOX_ERROR, "SANDBOX_ERROR")):
            self.assertEqual(status(replace(sample, last_status=probe)), expected)
        self.assertEqual(status(replace(sample, offline=True, last_status=S.TIMEOUT)), "OFFLINE")
        self.assertEqual(status(replace(sample, offline=True, last_status=S.LOCAL_ERROR)), "LOCAL_ERROR")

    def test_small(self):
        for width, height in ((99, 8), (117, 7), (1, 1), (10, 2)):
            rows = layout(self.view, self.config, height, width, 0)
            self.assertLessEqual(len(rows), height)
            self.assertLess(len(rows[0].text), width)
            if width >= 10:
                self.assertIn("100x8", rows[0].text)

    def test_paging_and_extreme_values(self):
        cfg = Config(hosts=("x" * 60, "b", "c", "d"))
        view = Monitor(cfg).snapshot()
        large = replace(view.targets[0], current_rtt_ms=1e100, outage_count=10**12,
                        last_status=S.SANDBOX_ERROR, total_downtime_s=1e20)
        view = replace(view, targets=(large, *view.targets[1:]))
        rows = layout(view, cfg, 8, 100, 0)
        self.assertTrue(all(len(r.text) < 100 for r in rows))
        self.assertIn("~", rows[3].text)
        self.assertIn("PgUp", rows[-1].text)
        self.assertTrue(layout(view, cfg, 8, 100, 0, page=1)[3].text.startswith("d "))
        self.assertEqual(len(layout(view, cfg, 9, 100, 0)), 9)

    def test_durations(self):
        self.assertEqual(duration(.5), "<1s")
        self.assertEqual(duration(3661), "01:01:01")
        self.assertEqual(duration(100 * 3600), "4d04:00")
