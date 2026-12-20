"""Pure, single-cell layout for the terminal dashboard."""

from dataclasses import dataclass

from .graph import sample_style, sparkline
from .. import __version__
from ..config import Config, DEFAULT_HOSTS
from ..models import PingStatus
from ..monitor import MonitorSnapshot
from ..stats import StatsSnapshot

MIN_WIDTH, MIN_HEIGHT = 100, 8
_COMPACT_STATUS = {
    "UNREACHABLE": "UNREACH", "DNS_ERROR": "DNS_ERR", "PERM_ERROR": "PERMERR",
    "SANDBOX_ERROR": "SANDBOX", "LOCAL_ERROR": "LOCAL", "CANCELLED": "CANCEL",
}
_MAIN = (("NOW", 7), ("MIN", 7), ("AVG", 7), ("MAX", 7), ("JITTER", 7),
         ("LOSS", 6), ("OUT", 4), ("DOWNTIME", 8))
_DETAIL = (("ELIGIBLE", 10), ("RECEIVED", 10), ("LOST", 8), ("LOSS60", 8),
           ("CURRENT", 12), ("LONGEST", 12), ("LAST UTC", 8))


@dataclass(frozen=True, slots=True)
class Row:
    text: str
    status: str = ""
    offset: int = 0
    graph_styles: tuple[str, ...] = ()


def duration(seconds: float) -> str:
    total = int(seconds)
    hours, remainder = divmod(total, 3600)
    minutes, secs = divmod(remainder, 60)
    if hours >= 100:
        return f"{hours // 24}d{hours % 24:02}:{minutes:02}"
    if 0 < seconds < 1:
        return "<1s"
    return f"{hours:02}:{minutes:02}:{secs:02}"


def status(s: StatsSnapshot) -> str:
    if s.last_status in (PingStatus.DNS_ERROR, PingStatus.PERMISSION_ERROR,
                         PingStatus.SANDBOX_ERROR, PingStatus.LOCAL_ERROR, PingStatus.CANCELLED):
        return s.last_status.name.replace("PERMISSION_ERROR", "PERM_ERROR")
    if s.offline:
        return "OFFLINE"
    if s.last_status in (PingStatus.TIMEOUT, PingStatus.UNREACHABLE):
        return s.last_status.name
    return "ONLINE" if s.last_status == PingStatus.SUCCESS else "UNKNOWN"


def percent(value: float | None) -> str:
    return "-" if value is None else f"{value:.1f}%"


def _rtt(value: float | None) -> str:
    if value is None:
        return "-"
    text = f"{value:.3f}" if 0 < value < 1 else f"{value:.1f}"
    return text if len(text) <= 7 and (text != "0.000" or value == 0) else f"{value:.1e}"


def _values(s: StatsSnapshot, detail: bool) -> tuple[str, ...]:
    if detail:
        return (str(s.eligible_count), str(s.received_count), str(s.lost_count),
                percent(s.rolling_loss_pct), duration(s.current_outage_s),
                duration(s.longest_outage_s))
    now = _rtt(s.current_rtt_ms)
    if s.current_upper_bound_ms is not None:
        now = f"<{s.current_upper_bound_ms:g}"
    return (now, _rtt(s.min_rtt_ms), _rtt(s.avg_rtt_ms), _rtt(s.max_rtt_ms),
            _rtt(s.jitter_ms), percent(s.session_loss_pct), str(s.outage_count),
            duration(s.total_downtime_s))


def _label(s: StatsSnapshot, view: MonitorSnapshot, config: Config) -> str:
    if view.gateway and s.target == view.gateway.address:
        return "Gateway"
    if config.hosts == DEFAULT_HOSTS:
        return dict(zip(DEFAULT_HOSTS, ("Cloudflare", "Google")))[s.target]
    return s.target.encode("ascii", "replace").decode()


def layout(view: MonitorSnapshot, config: Config, height: int, width: int,
           uptime: float, paused=False, detail=False, page=0, histories=None, ascii_only=False) -> list[Row]:
    usable = max(0, width - 1)
    if width < MIN_WIDTH or height < MIN_HEIGHT:
        return [Row("Min 100x8 | Q Quit"[:usable])] if height else []

    columns = _DETAIL if detail else _MAIN
    status_width = 13 if detail else 7
    available = usable - status_width - 1 - sum(size + 1 for _, size in columns)
    name_width = min(32, available) if detail else 10
    graph_width = 0 if detail else available - name_width - 1
    histories = histories or {}

    def row(name, state, values, history=()):
        if len(name) > name_width:
            name = name[:name_width - 1] + "~"
        label = state if detail else _COMPACT_STATUS.get(state, state)
        text = f"{name:<{name_width}} {label:<{status_width}}"
        for value, (_, size) in zip(values, columns):
            text += " " + (value if len(value) <= size else ">" * size).rjust(size)
        if graph_width:
            chart = "HISTORY" if state == "STATUS" else sparkline(
                history, graph_width, config.scale, config.ascii or ascii_only)
            text += " " + chart
        styles = ()
        if graph_width and not config.no_color:
            styles = tuple(sample_style(s, config.scale) for s in history[-graph_width:])
        return Row(text, label, name_width + 1, styles)

    capacity = height - 5
    count = len(view.targets) + int(view.waiting)
    pages = max(1, (count + capacity - 1) // capacity)
    page = min(page, pages - 1)
    mode = "PAUSED" if paused else "LIVE"
    title = "DETAIL" if detail else f"RTT (ms)   Scale 0-{config.scale:g}ms"
    header = (f"NetPing {__version__}   {mode} {view.csv_status}  Up {duration(uptime)}"
              f"   Interval {config.interval:g}s   {title}")
    keys = "P Resume" if paused else "P Pause"
    keys += "   V View   R Reset   Q Quit"
    if pages > 1:
        keys += f"   PgUp/PgDn {page + 1}/{pages}"
    rule = Row("-" * usable)
    rows = [Row(header[:usable]), rule, row("TARGET", "STATUS", [k for k, _ in columns])]
    start = page * capacity
    for index in range(start, min(start + capacity, count)):
        if view.waiting and index == 0:
            rows.append(row("Gateway", "WAITING", ["-"] * len(columns)))
        else:
            s = view.targets[index - int(view.waiting)]
            history = histories.get(s.target, ())
            values = _values(s, detail)
            if detail:
                values += (history[-1].timestamp.strftime("%H:%M:%S") if history else "-",)
            rows.append(row(_label(s, view, config), status(s), values, history))
    while len(rows) < 6:
        rows.append(Row(""))
    return rows + [rule, Row(keys[:usable])]
