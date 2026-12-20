import unittest
from dataclasses import FrozenInstanceError, replace
from datetime import datetime, timezone

from netping.config import Config
from netping.models import PingResult, PingStatus as S
from netping.stats import ConnectionState as State, TargetStats

HOST = "a.example"
WALL = datetime(2020, 1, 1, tzinfo=timezone.utc)


def probe(t, status=S.SUCCESS, rtt=10, *, bound=None, sent=True, target=HOST):
    return PingResult(target, status, sent=sent, monotonic_timestamp=t, timestamp=WALL,
                      rtt_ms=rtt if status == S.SUCCESS and bound is None else None,
                      rtt_upper_bound_ms=bound)


class StatsTests(unittest.TestCase):
    def setUp(self):
        self.config = Config(hosts=(HOST,), history=3, offline_after=2)
        self.stats = TargetStats(HOST, self.config)

    def add(self, t, *args, **kwargs):
        self.stats.update(probe(t, *args, **kwargs))
        return self.stats.snapshot(t)

    def test_initial(self):
        s = self.stats.snapshot(0)
        self.assertEqual(self.stats.history, ())
        self.assertEqual(s.state, State.UNKNOWN)
        self.assertFalse(s.offline)
        for value in (s.last_status, s.current_rtt_ms, s.current_upper_bound_ms,
                      s.min_rtt_ms, s.avg_rtt_ms, s.max_rtt_ms, s.jitter_ms,
                      s.session_loss_pct, s.rolling_loss_pct):
            self.assertIsNone(value)
        for count in (s.eligible_count, s.received_count, s.lost_count, s.rolling_count,
                      s.consecutive_failures, s.outage_count, s.current_outage_s,
                      s.total_downtime_s, s.longest_outage_s):
            self.assertEqual(count, 0)

    def test_exact(self):
        for t, rtt in enumerate((10, 20, 15, 25)):
            s = self.add(t, rtt=rtt)
        self.assertEqual((s.current_rtt_ms, s.min_rtt_ms, s.avg_rtt_ms, s.max_rtt_ms),
                         (25, 10, 17.5, 25))
        self.assertAlmostEqual(s.jitter_ms, 25 / 3)
        self.assertEqual((s.session_loss_pct, s.rolling_loss_pct), (0, 0))

    def test_zero_and_fraction(self):
        s = self.add(0, rtt=0)
        self.assertIsNone(s.jitter_ms)
        self.assertEqual(s.avg_rtt_ms, 0)
        s = self.add(1, rtt=.001)
        self.assertEqual((s.min_rtt_ms, s.avg_rtt_ms, s.jitter_ms), (0, .0005, .001))

    def test_jitter_breaks(self):
        for gap in (probe(2, S.TIMEOUT), probe(2, S.LOCAL_ERROR), probe(2, bound=1),
                    probe(2, S.UNREACHABLE, sent=False)):
            with self.subTest(gap=gap):
                self.stats.reset()
                self.add(0)
                self.add(1, rtt=20)
                self.stats.update(gap)
                s = self.stats.snapshot(2)
                self.assertIsNone(s.current_rtt_ms)
                self.assertEqual((s.min_rtt_ms, s.avg_rtt_ms, s.max_rtt_ms), (10, 15, 20))
                self.assertEqual(self.add(3, rtt=100).jitter_ms, 10)
                self.assertEqual(self.add(4, rtt=104).jitter_ms, 7)

    def test_bound_only_and_recovery(self):
        self.add(0, S.TIMEOUT)
        s = self.add(1, bound=1)
        self.assertEqual((s.state, s.received_count, s.current_upper_bound_ms), (State.UP, 1, 1))
        self.assertEqual((s.total_downtime_s, s.session_loss_pct), (1, 50))
        for value in (s.current_rtt_ms, s.min_rtt_ms, s.max_rtt_ms, s.avg_rtt_ms, s.jitter_ms):
            self.assertIsNone(value)
        self.assertIsNone(self.add(2).current_upper_bound_ms)
        self.assertIsNone(self.stats.snapshot(2).jitter_ms)

    def test_excluded(self):
        for status in (S.DNS_ERROR, S.PERMISSION_ERROR, S.SANDBOX_ERROR, S.LOCAL_ERROR,
                       S.CANCELLED, S.TIMEOUT, S.UNREACHABLE):
            s = self.add(0, status, sent=status not in (S.TIMEOUT, S.UNREACHABLE))
            self.assertEqual((s.last_status, s.state, s.eligible_count), (status, State.UNKNOWN, 0))
            self.assertIsNone(s.session_loss_pct)
            self.assertIsNone(s.rolling_loss_pct)
        self.add(1)
        s = self.add(2, S.LOCAL_ERROR)
        self.assertEqual((s.state, s.lost_count, s.last_status), (State.UP, 0, S.LOCAL_ERROR))
        self.assertIsNone(s.current_rtt_ms)

    def test_window(self):
        self.add(0, S.TIMEOUT)
        s = self.add(1, S.UNREACHABLE)
        self.assertEqual((s.session_loss_pct, s.rolling_loss_pct), (100, 100))
        for t in range(2, 60):
            s = self.add(t)
        self.assertEqual(s.rolling_count, 60)
        self.assertAlmostEqual(s.rolling_loss_pct, 2 / 60 * 100)
        self.assertEqual(self.add(60, S.CANCELLED).rolling_loss_pct, s.rolling_loss_pct)
        s = self.add(61)
        self.assertAlmostEqual(s.rolling_loss_pct, 100 / 60)
        self.assertAlmostEqual(s.session_loss_pct, 200 / 61)
        self.assertEqual(self.add(62).rolling_loss_pct, 0)

    def test_timeline(self):
        for t in range(7):
            s = self.add(t, S.TIMEOUT if 2 <= t <= 5 else S.SUCCESS)
        self.assertEqual((s.eligible_count, s.received_count, s.lost_count), (7, 3, 4))
        self.assertAlmostEqual(s.session_loss_pct, 4 / 7 * 100)
        self.assertEqual((s.outage_count, s.total_downtime_s, s.longest_outage_s,
                          s.current_outage_s, s.state), (1, 4, 4, 0, State.UP))

    def test_offline_threshold(self):
        s = self.add(0, S.TIMEOUT)
        self.assertEqual((s.state, s.offline, s.outage_count), (State.DOWN, False, 1))
        s = self.add(1, S.DNS_ERROR)
        self.assertEqual((s.consecutive_failures, s.offline, s.current_outage_s), (1, False, 1))
        self.assertTrue(self.add(2, S.UNREACHABLE).offline)
        s = self.add(3, S.LOCAL_ERROR)
        self.assertEqual((s.consecutive_failures, s.offline, s.outage_count), (2, True, 1))
        s = self.add(4, bound=1)
        self.assertEqual((s.consecutive_failures, s.offline, s.total_downtime_s), (0, False, 4))

    def test_active_and_completed(self):
        self.add(0, S.TIMEOUT)
        self.add(3)
        self.add(5, S.UNREACHABLE)
        s = self.stats.snapshot(6)
        self.assertEqual((s.outage_count, s.total_downtime_s, s.longest_outage_s), (2, 4, 3))
        self.assertEqual(s, self.stats.snapshot(6))
        s = self.stats.snapshot(9)
        self.assertEqual((s.current_outage_s, s.total_downtime_s, s.longest_outage_s), (4, 7, 4))
        self.assertEqual(self.add(10).total_downtime_s, 8)

    def test_history_and_immutability(self):
        for t in range(3):
            old = self.add(t)
        history = self.stats.history
        self.assertEqual(len(history), 3)
        self.add(3, S.TIMEOUT)
        self.assertEqual([p.monotonic_timestamp for p in self.stats.history], [1, 2, 3])
        self.assertEqual((history[0].monotonic_timestamp, old.eligible_count), (0, 3))
        with self.assertRaises(FrozenInstanceError):
            old.state = State.DOWN
        with self.assertRaises(FrozenInstanceError):
            history[0].sent = False
        with self.assertRaises(TypeError):
            history[0] = probe(1)

    def test_reset(self):
        for state in State:
            with self.subTest(state=state):
                self.stats.reset()
                if state != State.UNKNOWN:
                    self.add(1, S.TIMEOUT)
                    self.add(2)
                    self.add(3, rtt=20)
                if state == State.DOWN:
                    self.add(4, S.TIMEOUT)
                self.assertEqual(self.stats.snapshot(4).state, state)
                self.stats.reset()
                self.assertEqual(self.stats.snapshot(0), TargetStats(HOST, self.config).snapshot(0))
                self.assertEqual(self.stats.history, ())
                self.assertIsNone(self.add(0).jitter_ms)
                self.assertFalse(self.add(1, S.TIMEOUT).offline)
                self.assertTrue(self.add(2, S.TIMEOUT).offline)
                self.add(3)
                self.assertEqual(len(self.stats.history), 3)

    def test_isolation_and_rejection(self):
        other = TargetStats("b.example", self.config)
        foreign = probe(2, target="b.example")
        other.update(foreign)
        before = self.add(2, S.TIMEOUT)
        history = self.stats.history
        for bad in (foreign, probe(1), probe(float("nan")), probe(float("inf")),
                    replace(probe(3), rtt_ms=-1)):
            with self.assertRaises(ValueError):
                self.stats.update(bad)
            self.assertEqual(self.stats.snapshot(2), before)
            self.assertEqual(self.stats.history, history)
        for t in (1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                self.stats.snapshot(t)
        self.assertEqual(self.stats.snapshot(2), before)
        self.assertEqual(other.snapshot(2).state, State.UP)
        self.assertEqual(self.add(2).total_downtime_s, 0)

    def test_bounded_session(self):
        for t in range(10_000):
            self.stats.update(probe(t, S.TIMEOUT if t % 4 == 0 else S.SUCCESS, t % 4))
        s = self.stats.snapshot(10_000)
        self.assertEqual((len(self.stats.history), s.rolling_count), (3, 60))
        self.assertEqual((s.eligible_count, s.received_count, s.lost_count), (10000, 7500, 2500))
        self.assertEqual((s.session_loss_pct, s.rolling_loss_pct), (25, 25))
        self.assertEqual((s.min_rtt_ms, s.avg_rtt_ms, s.max_rtt_ms, s.jitter_ms), (1, 2, 3, 1))
        self.assertEqual((s.outage_count, s.total_downtime_s), (2500, 2500))
