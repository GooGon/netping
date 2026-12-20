"""Optional single-writer, bounded CSV export."""

import asyncio
import csv
from dataclasses import astuple, fields
import os
from pathlib import Path
from queue import Empty, Full, Queue
import stat
from threading import Event, Thread
from time import monotonic

from .models import PingResult
from .stats import StatsSnapshot

HEADER = ("timestamp", "sent", "loss_eligible", *(f.name for f in fields(StatsSnapshot)))


def _open_regular(path, flags):
    fd = os.open(path, flags | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
    if not stat.S_ISREG(os.fstat(fd).st_mode):
        os.close(fd)
        raise OSError("Expected a regular file")
    return fd


class CsvLog:
    def __init__(self, path: Path):
        self.path = path
        self.error = False
        self.dropped = 0
        self._queue = Queue(maxsize=1024)
        self._stop = Event()
        self._thread = Thread(target=self._write, daemon=True)

    def start(self):
        try:
            self._thread.start()
        except RuntimeError:
            self.error = True

    def submit(self, probe: PingResult, stats: StatsSnapshot):
        if self.error:
            return
        try:
            self._queue.put_nowait((probe, stats))
        except Full:
            self.dropped += 1

    async def close(self):
        self._stop.set()
        deadline = monotonic() + 2
        while self._thread.is_alive():
            if monotonic() >= deadline:
                self.error = True
                return
            await asyncio.sleep(.01)

    def _write(self):
        try:
            with open(self.path, "a+", encoding="utf-8", newline="", opener=_open_regular) as stream:
                writer = csv.writer(stream)
                stream.seek(0)
                first = stream.readline(4096)
                if first:
                    if not first.endswith("\n") or tuple(next(csv.reader([first]))) != HEADER:
                        raise ValueError("Incompatible CSV header")
                    if os.pread(stream.fileno(), 1, os.fstat(stream.fileno()).st_size - 1) != b"\n":
                        raise ValueError("Incomplete CSV row")
                else:
                    writer.writerow(HEADER)
                    stream.flush()
                last_flush = monotonic()
                while not self._stop.is_set() or not self._queue.empty():
                    try:
                        probe, stats = self._queue.get(timeout=.05)
                    except Empty:
                        pass
                    else:
                        writer.writerow((probe.timestamp.isoformat(), probe.sent,
                                         probe.loss_eligible, *astuple(stats)))
                    if monotonic() - last_flush >= 1:
                        stream.flush()
                        last_flush = monotonic()
        except (OSError, ValueError, csv.Error):
            self.error = True
