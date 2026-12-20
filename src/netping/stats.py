"""Incremental statistics for one target, with an explicit monotonic clock."""

from collections import deque
from dataclasses import dataclass
from enum import StrEnum, auto
from math import isfinite

from .config import Config
from .models import PingResult, PingStatus


class ConnectionState(StrEnum):
    UNKNOWN = auto()
    UP = auto()
    DOWN = auto()


@dataclass(frozen=True, slots=True)
class StatsSnapshot:
    target: str
    state: ConnectionState
    last_status: PingStatus | None
    consecutive_failures: int
    offline: bool
    current_rtt_ms: float | None
    current_upper_bound_ms: float | None
    min_rtt_ms: float | None
    avg_rtt_ms: float | None
    max_rtt_ms: float | None
    jitter_ms: float | None
    eligible_count: int
    received_count: int
    lost_count: int
    session_loss_pct: float | None
    rolling_count: int
    rolling_loss_pct: float | None
    outage_count: int
    current_outage_s: float
    total_downtime_s: float
    longest_outage_s: float


class TargetStats:
    def __init__(self, target: str, config: Config):
        self._target = target
        self._config = config
        self.reset()

    def reset(self) -> None:
        """Start an empty session with the same target and settings."""
        self._history: deque[PingResult] = deque(maxlen=self._config.history)
        self._window: deque[bool] = deque(maxlen=60)
        self._window_lost = self._eligible = self._lost = 0
        self._current: float | None = None
        self._bound: float | None = None
        self._minimum: float | None = None
        self._maximum: float | None = None
        self._rtt_sum = self._delta_sum = 0.0
        self._rtt_count = self._pairs = 0
        self._failures = self._outages = 0
        self._down_since: float | None = None
        self._downtime = self._longest = 0.0

    @property
    def history(self) -> tuple[PingResult, ...]:
        """Return a detached sequence, oldest first."""
        return tuple(self._history)

    def _check_time(self, now: float) -> None:
        if not isfinite(now) or (self._history and now < self._history[-1].monotonic_timestamp):
            raise ValueError("Expected a finite time at or after the last observation")

    def update(self, result: PingResult) -> None:
        """Record a probe without inferring eligibility from diagnostics."""
        if result.target != self._target:
            raise ValueError("Mismatched target")
        now = result.monotonic_timestamp
        self._check_time(now)
        success = result.status == PingStatus.SUCCESS
        bound = result.rtt_upper_bound_ms if success else None
        rtt = result.rtt_ms if success and bound is None else None
        if rtt is not None and (not isfinite(rtt) or rtt < 0):
            raise ValueError("Invalid RTT")
        if bound is not None and (not isfinite(bound) or bound < 0):
            raise ValueError("Invalid RTT bound")

        if rtt is not None:
            self._rtt_count += 1
            self._rtt_sum += rtt
            self._minimum = rtt if self._minimum is None else min(self._minimum, rtt)
            self._maximum = rtt if self._maximum is None else max(self._maximum, rtt)
            if self._current is not None:
                self._pairs += 1
                self._delta_sum += abs(rtt - self._current)
        # A gap breaks adjacency without discarding earlier pairs.
        self._current, self._bound = rtt, bound
        self._history.append(result)
        if result.loss_eligible:
            self._record_eligible(now, lost=not success)

    def _record_eligible(self, now: float, lost: bool) -> None:
        self._eligible += 1
        self._lost += lost
        if len(self._window) == self._window.maxlen:
            self._window_lost -= self._window[0]
        self._window.append(lost)
        self._window_lost += lost

        if lost:
            self._failures += 1
            if self._down_since is None:
                self._down_since = now
                self._outages += 1
        else:
            self._failures = 0
            if self._down_since is not None:
                duration = now - self._down_since
                self._downtime += duration
                self._longest = max(self._longest, duration)
                self._down_since = None

    def snapshot(self, now: float) -> StatsSnapshot:
        """Read session statistics at monotonic time now, in seconds."""
        self._check_time(now)
        state = ConnectionState.UNKNOWN
        active = 0.0
        if self._down_since is not None:
            state = ConnectionState.DOWN
            active = now - self._down_since
        elif self._eligible:
            state = ConnectionState.UP
        window = len(self._window)
        return StatsSnapshot(
            target=self._target, state=state,
            last_status=self._history[-1].status if self._history else None,
            consecutive_failures=self._failures,
            offline=self._failures >= self._config.offline_after,
            current_rtt_ms=self._current, current_upper_bound_ms=self._bound,
            min_rtt_ms=self._minimum, max_rtt_ms=self._maximum,
            avg_rtt_ms=self._rtt_sum / self._rtt_count if self._rtt_count else None,
            jitter_ms=self._delta_sum / self._pairs if self._pairs else None,
            eligible_count=self._eligible, received_count=self._eligible - self._lost,
            lost_count=self._lost,
            session_loss_pct=self._lost / self._eligible * 100 if self._eligible else None,
            rolling_count=window,
            rolling_loss_pct=self._window_lost / window * 100 if window else None,
            outage_count=self._outages, current_outage_s=active,
            total_downtime_s=self._downtime + active,
            longest_outage_s=max(self._longest, active),
        )
