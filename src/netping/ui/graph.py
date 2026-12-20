"""One cell per observation, newest on the right."""

from ..models import PingResult, PingStatus as S

BRAILLE = "⣀⣤⣶⣿"
ASCII = ".:-=+*#@"


def supports_braille(encoding: str) -> bool:
    try:
        BRAILLE.encode(encoding)
    except (LookupError, UnicodeError):
        return False
    return True


def _cell(sample: PingResult, scale: float, levels: str) -> str:
    if sample.status == S.SUCCESS:
        if sample.rtt_upper_bound_ms is not None:
            return "<"
        if sample.rtt_ms is None:
            return "?"
        ratio = min(1.0, sample.rtt_ms / scale)
        return levels[min(len(levels) - 1, int(ratio * len(levels)))]
    if sample.status == S.TIMEOUT:
        return "T" if sample.loss_eligible else "t"
    if sample.loss_eligible:
        return "X"
    return "?" if sample.status == S.CANCELLED else "!"


def sample_style(sample: PingResult, scale: float) -> str:
    if sample.status == S.SUCCESS:
        if (sample.rtt_upper_bound_ms is None and sample.rtt_ms is not None
                and sample.rtt_ms >= 0.8 * scale):
            return "HIGH"
    elif sample.loss_eligible:
        return "LOSS"
    return ""


def sparkline(history, width: int, scale: float, ascii_only: bool) -> str:
    if width <= 0:
        return ""
    levels = ASCII if ascii_only else BRAILLE
    return "".join(_cell(s, scale, levels) for s in history[-width:]).rjust(width)
