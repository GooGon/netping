import io
import subprocess
import sys
import unittest
from contextlib import redirect_stderr
from pathlib import Path

from netping.cli import parse_args
from netping.config import Config


class CliTests(unittest.TestCase):
    def invoke(self, *args):
        return subprocess.run([sys.executable, "-B", "-m", "netping", *args],
                              capture_output=True, text=True, timeout=5)

    def test_help(self):
        result = self.invoke("--help")
        self.assertEqual(result.returncode, 0)
        for option in ("--version", "--history", "--csv", "--gateway", "--offline-after"):
            self.assertIn(option, result.stdout)

    def test_version(self):
        result = self.invoke("--version")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.strip(), "netping 1.0.0")

    def test_default(self):
        self.assertEqual(parse_args([]), Config())
        result = self.invoke()
        self.assertEqual(result.returncode, 0)
        self.assertIn("default gateway, 1.1.1.1, 8.8.8.8", result.stdout)
        self.assertIn("Monitoring requires an interactive terminal.", result.stdout)

    def test_mixed_options(self):
        cfg = parse_args(["localhost", "-i", ".5", "-t", "2", "-4", "192.0.2.2",
                          "-g", "--history", "90", "--offline-after", "4",
                          "--ascii", "--no-color", "--csv", "local log.csv"])
        self.assertEqual(cfg, Config(hosts=("localhost", "192.0.2.2"), gateway=True,
                                    interval=.5, timeout=2, history=90, offline_after=4,
                                    family=4, ascii=True, no_color=True, csv=Path("local log.csv")))

    def test_gateway_only(self):
        self.assertEqual(parse_args(["--gateway"]), Config(gateway=True))

    def test_manual_ipv6(self):
        cfg = parse_args(["-6", "--gateway-ip", "2001:db8::1", "::1"])
        self.assertTrue(cfg.gateway)
        self.assertEqual(cfg.hosts, ("::1",))
        self.assertEqual(cfg.family, 6)

    def test_invalid_options(self):
        for args in ("-4 -6", "-6", "-4 ::1", "-6 1.1.1.1", "--gateway-ip example.org",
                     "--gateway-ip ::1 -4", "--history 0", "--history 2.5", "--offline-after 0",
                     "-i nan", "-t inf", "--interval -1", "--timeout 0", "--csv", "--unknown",
                     "--hist 2", "bad..host", "-- -x"):
            stderr = io.StringIO()
            with self.subTest(args=args), redirect_stderr(stderr):
                with self.assertRaises(SystemExit) as err:
                    parse_args(args.split())
                self.assertEqual(err.exception.code, 2)
                self.assertIn("error:", stderr.getvalue())

    def test_empty_csv(self):
        result = self.invoke("--csv", "")
        self.assertEqual(result.returncode, 2)
        self.assertNotIn("Traceback", result.stderr)
