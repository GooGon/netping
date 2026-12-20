"""Nonblocking curses dashboard. Only this module writes to the screen."""

import asyncio
import curses
from time import monotonic

from ..config import Config
from ..monitor import Monitor, MonitorSnapshot
from .layout import MIN_HEIGHT, MIN_WIDTH, duration, layout, percent, status


def _colors(disabled):
    if disabled or not curses.has_colors():
        return {}
    try:
        curses.use_default_colors()
        for pair, color in enumerate((curses.COLOR_GREEN, curses.COLOR_YELLOW,
                                      curses.COLOR_RED, curses.COLOR_CYAN), 1):
            curses.init_pair(pair, color, -1)
        return {name: curses.color_pair(pair) for name, pair in (
            ("ONLINE", 1), ("TIMEOUT", 2), ("UNREACHABLE", 2), ("OFFLINE", 3),
            ("WAITING", 4), ("UNKNOWN", 4), ("ERROR", 2))}
    except curses.error:
        return {}


def _draw(screen, rows, previous, colors):
    if rows == previous:
        return
    for y in range(max(len(previous), len(rows))):
        if y < min(len(rows), len(previous)) and rows[y] == previous[y]:
            continue
        screen.move(y, 0)
        screen.clrtoeol()
        if y >= len(rows):
            continue
        row = rows[y]
        attr = curses.A_BOLD if y in (0, 2) else curses.A_NORMAL
        screen.addstr(y, 0, row.text, attr)
        if row.status and y > 2:
            color = colors.get(row.status, colors.get("ERROR", 0))
            screen.chgat(y, row.offset, len(row.status), color | curses.A_BOLD)
    screen.noutrefresh()
    curses.doupdate()


async def dashboard(screen, config: Config) -> MonitorSnapshot:
    screen.nodelay(True)
    screen.keypad(True)
    try:
        curses.curs_set(0)
    except curses.error:
        pass
    colors = _colors(config.no_color)
    paused = detail = False
    page = 0
    previous = []
    size = None
    started = monotonic()
    async with Monitor(config) as monitor:
        view = monitor.snapshot()
        elapsed = 0.0
        try:
            while True:
                key = screen.getch()
                height, width = screen.getmaxyx()
                fits = height >= MIN_HEIGHT and width >= MIN_WIDTH
                if key in (ord("q"), ord("Q"), 3):
                    break
                if key in (ord("p"), ord("P")):
                    paused = not paused
                elif key in (ord("v"), ord("V")) and fits:
                    detail = not detail
                elif key in (ord("r"), ord("R")):
                    monitor.reset()
                    view = monitor.snapshot()
                    page = 0
                elif fits and key in (curses.KEY_NPAGE, curses.KEY_PPAGE):
                    page = max(0, page + (1 if key == curses.KEY_NPAGE else -1))

                if not paused:
                    view = monitor.snapshot()
                    elapsed = monotonic() - started
                if size != (height, width) or key == curses.KEY_RESIZE:
                    screen.erase()
                    previous = []
                    size = height, width
                if fits:
                    last = max(0, len(view.targets) + int(view.waiting) - 1) // (height - 5)
                    page = min(page, last)
                rows = layout(view, config, height, width, elapsed, paused, detail, page)
                try:
                    _draw(screen, rows, previous, colors)
                    previous = rows
                except curses.error:
                    # A resize may invalidate coordinates during a frame.
                    if screen.getmaxyx() == size:
                        raise
                    size = None
                await asyncio.sleep(.2)
        except asyncio.CancelledError:
            # asyncio.run translates the first SIGINT into main task cancellation.
            pass
        return monitor.snapshot()


def summary(view: MonitorSnapshot) -> str:
    lines = ["NetPing | Session summary"]
    if view.waiting:
        lines.append("Gateway WAITING")
    for s in view.targets:
        label = "Gateway" if view.gateway and s.target == view.gateway.address else s.target
        avg = "-" if s.avg_rtt_ms is None else f"{s.avg_rtt_ms:g}ms"
        lines.append(f"{label} {status(s)}  RX {s.received_count}/{s.eligible_count}"
                     f"  Loss {percent(s.session_loss_pct)}  Avg {avg}"
                     f"  Out {s.outage_count}  Down {duration(s.total_downtime_s)}"
                     f"  Longest {duration(s.longest_outage_s)}")
    return "\n".join(lines)


def run(config: Config) -> str:
    view = curses.wrapper(lambda screen: asyncio.run(dashboard(screen, config)))
    return summary(view)
