"""A single probe result without monitoring state."""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import StrEnum, auto
from time import monotonic


class PingStatus(StrEnum):
    SUCCESS = auto()
    TIMEOUT = auto()
    UNREACHABLE = auto()
    DNS_ERROR = auto()
    PERMISSION_ERROR = auto()
    SANDBOX_ERROR = auto()
    LOCAL_ERROR = auto()
    CANCELLED = auto()


@dataclass(frozen=True, slots=True)
class PingResult:
    target: str
    status: PingStatus
    resolved_ip: str | None = None
    exit_code: int | None = None
    sent: bool = False  # True only when there is evidence of transmission.
    rtt_ms: float | None = None
    rtt_upper_bound_ms: float | None = None
    error: str | None = None
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    monotonic_timestamp: float = field(default_factory=monotonic)

    @property
    def loss_eligible(self) -> bool:
        return self.sent and self.status in (
            PingStatus.SUCCESS, PingStatus.TIMEOUT, PingStatus.UNREACHABLE
        )
