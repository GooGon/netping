"""Concurrent monitoring on the caller's asyncio event loop."""

import asyncio
from dataclasses import dataclass
from time import monotonic

from .config import Config
from .csvlog import CsvLog
from .gateway import Gateway, detect_gateway
from .models import PingResult, PingStatus
from .ping import ping_once
from .stats import StatsSnapshot, TargetStats

_ROUTE_INTERVAL = 5.0


@dataclass(frozen=True, slots=True)
class MonitorSnapshot:
    gateway: Gateway | None
    waiting: bool
    targets: tuple[StatsSnapshot, ...]
    csv_status: str = ""


class Monitor:
    """Use as an async context manager. Read snapshots on the same loop."""

    def __init__(self, config: Config):
        self._config = config
        manual = config.gateway_ip
        self._dynamic = config.gateway and manual is None
        self._gateway = Gateway(manual, "") if manual else None
        hosts = (manual, *config.hosts) if manual else config.hosts
        self._hosts = tuple(dict.fromkeys(hosts))
        self._stats = {host: TargetStats(host, config) for host in self._hosts}
        self._tasks: list[asyncio.Task] = []
        self._log: CsvLog | None = None
        self._slots = asyncio.Semaphore(16)

    async def __aenter__(self):
        if self._tasks:
            raise RuntimeError("Monitor already running")
        if self._dynamic:
            self._gateway = None
            self._stats = {host: self._stats[host] for host in self._hosts}
        if self._config.csv:
            self._log = CsvLog(self._config.csv)
            self._log.start()
        self._tasks = [asyncio.create_task(self._worker(host)) for host in self._hosts]
        if self._dynamic:
            self._tasks.append(asyncio.create_task(self._watch_routes()))
        return self

    async def __aexit__(self, exc_type, exc, tb):
        for task in self._tasks:
            task.cancel()
        await asyncio.gather(*self._tasks, return_exceptions=True)
        self._tasks.clear()
        if self._log:
            await self._log.close()

    def csv_status(self) -> str:
        if not self._log:
            return ""
        if self._log.error:
            return "CSV ERROR"
        if self._log.dropped:
            return f"CSV DROP {self._log.dropped}"
        return "CSV"

    def snapshot(self) -> MonitorSnapshot:
        now = monotonic()
        return MonitorSnapshot(
            self._gateway, self._dynamic and self._gateway is None,
            tuple(stats.snapshot(now) for stats in self._stats.values()), self.csv_status(),
        )

    def history(self, target: str) -> tuple[PingResult, ...]:
        return self._stats[target].history

    def reset(self) -> None:
        """Replace sessions so in-flight results cannot enter a new session."""
        self._stats = {host: TargetStats(host, self._config) for host in self._stats}

    def _set_route(self, route: Gateway | None) -> None:
        # Keep one worker per address even when a configured host is the gateway.
        previous = self._gateway
        self._gateway = route
        fixed = {host: self._stats[host] for host in self._hosts}
        if previous and previous.address in fixed:
            fixed[previous.address] = TargetStats(previous.address, self._config)
        self._stats = {}
        if route:
            self._stats[route.address] = TargetStats(route.address, self._config)
            fixed.pop(route.address, None)
        self._stats.update(fixed)

    async def _watch_routes(self) -> None:
        worker = None
        try:
            while True:
                try:
                    route = await detect_gateway(self._config.family)
                except Exception:
                    route = None
                if route != self._gateway:
                    if worker is not None:
                        worker.cancel()
                        await asyncio.gather(worker, return_exceptions=True)
                        worker = None
                    self._set_route(route)
                    if route and route.address not in self._hosts:
                        worker = asyncio.create_task(self._worker(route.address))
                await asyncio.sleep(_ROUTE_INTERVAL)
        finally:
            if worker is not None:
                worker.cancel()
                await asyncio.gather(worker, return_exceptions=True)

    async def _worker(self, host: str) -> None:
        while True:
            async with self._slots:
                started = monotonic()
                stats = self._stats[host]
                try:
                    result = await ping_once(host, self._config)
                except Exception as exc:
                    result = PingResult(host, PingStatus.LOCAL_ERROR, error=type(exc).__name__)
                if stats is self._stats[host]:
                    stats.update(result)
                    if self._log:
                        self._log.submit(result, stats.snapshot(result.monotonic_timestamp))
            delay = self._config.interval - (monotonic() - started)
            # Skip missed periods instead of probing again immediately.
            await asyncio.sleep(delay if delay > 0 else self._config.interval)
