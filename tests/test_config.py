import unittest
from dataclasses import FrozenInstanceError

from netping.config import Config


class ConfigTests(unittest.TestCase):
    def test_defaults(self):
        cfg = Config()
        self.assertEqual(cfg.hosts, ("1.1.1.1", "8.8.8.8"))
        self.assertTrue(cfg.gateway)
        self.assertIsNone(cfg.gateway_ip)
        self.assertEqual((cfg.interval, cfg.timeout, cfg.history, cfg.offline_after),
                         (1.0, 1.0, 60, 3))
        self.assertIsNone(cfg.csv)
        self.assertFalse(cfg.no_color or cfg.ascii or cfg.family)

    def test_immutable(self):
        with self.assertRaises(FrozenInstanceError):
            Config().history = 100

    def test_explicit_hosts(self):
        cfg = Config(hosts=("localhost", "a-b.example.", "::1"))
        self.assertFalse(cfg.gateway)
        self.assertEqual(len(cfg.hosts), 3)

    def test_dynamic_gateway_only(self):
        self.assertEqual(Config(gateway=True, family=6).hosts, ())

    def test_manual_gateway(self):
        cfg = Config(gateway_ip="192.0.2.1")
        self.assertTrue(cfg.gateway)
        self.assertEqual(cfg.hosts, ())

    def test_invalid_numbers(self):
        for kwargs in (dict(interval=0), dict(timeout=float("nan")), dict(history=1.5),
                       dict(offline_after=-1), dict(family=5)):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                Config(**kwargs)

    def test_invalid_hosts(self):
        for host in ("", "-x", "x y", "a..b", "a-", "999.1.1.1", "a" * 64, "abc;id"):
            with self.subTest(host=host), self.assertRaises(ValueError):
                Config(hosts=(host,))
