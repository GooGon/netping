import asyncio
import csv
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from netping.config import Config
from netping.csvlog import CsvLog, HEADER
from netping.models import PingResult, PingStatus as S
from netping.monitor import Monitor
from netping.stats import TargetStats


class CsvTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        folder = self.enterContext(tempfile.TemporaryDirectory(dir="."))
        self.path = Path(folder) / "test.csv"
        self.cfg = Config(hosts=("a.example",), csv=self.path)

    async def test_append_and_missing(self):
        stats = TargetStats("a.example", self.cfg)
        for probe in (PingResult("a.example", S.SUCCESS, sent=True, rtt_upper_bound_ms=1),
                      PingResult("a.example", S.LOCAL_ERROR)):
            log = CsvLog(self.path)
            log.start()
            stats.update(probe)
            log.submit(probe, stats.snapshot(probe.monotonic_timestamp))
            await log.close()
            self.assertFalse(log.error)
        with self.path.open() as source:
            rows = list(csv.DictReader(source))
        self.assertEqual(len(rows), 2)
        self.assertEqual(tuple(rows[0]), HEADER)
        self.assertEqual(rows[0]["current_upper_bound_ms"], "1")
        self.assertEqual(rows[0]["current_rtt_ms"], "")
        self.assertEqual(rows[1]["last_status"], "local_error")
        self.assertEqual(rows[1]["lost_count"], "0")
        self.assertEqual(rows[1]["timestamp"], probe.timestamp.isoformat())

    async def test_incompatible_and_missing_path(self):
        self.path.write_text("other,data\n")
        for path in (self.path, self.path / "missing"):
            log = CsvLog(path)
            log.start()
            await log.close()
            self.assertTrue(log.error)
        self.assertEqual(self.path.read_text(), "other,data\n")

    async def test_monitor_without_display(self):
        probe = PingResult("a.example", S.SUCCESS, sent=True, rtt_ms=1)
        with patch("netping.monitor.ping_once", return_value=probe):
            async with Monitor(self.cfg) as monitor:
                await asyncio.sleep(0)
                monitor.reset()
        self.assertEqual(len(self.path.read_text().splitlines()), 2)
        with patch("netping.monitor.CsvLog") as logger:
            async with Monitor(Config(hosts=("a.example",))):
                pass
            logger.assert_not_called()

    async def test_bounded(self):
        log = CsvLog(self.path)
        probe = PingResult("a.example", S.LOCAL_ERROR)
        stats = TargetStats("a.example", self.cfg).snapshot(0)
        for _ in range(1025):
            log.submit(probe, stats)
        self.assertEqual(log.dropped, 1)

    async def test_write_failure_isolated(self):
        probe = PingResult("a.example", S.SUCCESS, sent=True, rtt_ms=2)
        with patch("netping.csvlog.csv.writer") as writer, \
                patch("netping.monitor.ping_once", return_value=probe):
            writer.return_value.writerow.side_effect = OSError("disk full")
            async with Monitor(self.cfg) as monitor:
                await asyncio.sleep(0)
            self.assertEqual(monitor.csv_status(), "CSV ERROR")
            self.assertEqual(monitor.snapshot().targets[0].received_count, 1)
