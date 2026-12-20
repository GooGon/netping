"""Validate configuration without network or file system access."""

from dataclasses import dataclass
from ipaddress import ip_address
from math import isfinite
from pathlib import Path
import re

DEFAULT_HOSTS = ("1.1.1.1", "8.8.8.8")
_LABEL = re.compile(r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?")


def validate_target(value: str, family: int, *, literal: bool = False) -> None:
    if not value or any(c.isspace() or not c.isprintable() for c in value):
        raise ValueError(f"invalid target: {value!r}")
    try:
        address = ip_address(value)
    except ValueError:
        if literal:
            raise ValueError("--gateway-ip requires an IP address") from None
        name = value.removesuffix(".")
        if (len(name) > 253 or re.fullmatch(r"[0-9.]+", name)
                or not all(_LABEL.fullmatch(part) for part in name.split("."))):
            raise ValueError(f"invalid hostname: {value!r}") from None
    else:
        if family and family != address.version:
            raise ValueError(f"{value} is not an IPv{family} address")


@dataclass(frozen=True, slots=True)
class Config:
    hosts: tuple[str, ...] = ()
    gateway: bool = False
    gateway_ip: str | None = None
    interval: float = 1.0
    timeout: float = 1.0
    history: int = 60
    offline_after: int = 3
    csv: Path | None = None
    no_color: bool = False
    ascii: bool = False
    family: int = 0
    scale: float = 200.0

    def __post_init__(self) -> None:
        if self.family not in (0, 4, 6):
            raise ValueError("IP family must be 0, 4, or 6")
        for key in ("interval", "timeout", "scale"):
            value = getattr(self, key)
            if not isfinite(value) or value <= 0:
                raise ValueError(f"--{key} must be positive and finite")
        for key in ("history", "offline_after"):
            value = getattr(self, key)
            if type(value) is not int or value <= 0:
                raise ValueError(f"--{key.replace('_', '-')} must be a positive integer")
        if self.gateway_ip is not None:
            validate_target(self.gateway_ip, self.family, literal=True)
            object.__setattr__(self, "gateway", True)
        if not self.hosts and not self.gateway:
            if self.family == 6:
                raise ValueError("the default targets use IPv4. Specify a host or --gateway with -6")
            object.__setattr__(self, "hosts", DEFAULT_HOSTS)
            object.__setattr__(self, "gateway", True)
        for host in self.hosts:
            validate_target(host, self.family)
