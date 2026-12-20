import curses
import sys

from .cli import parse_args
from .ui.screen import run


def main() -> int:
    config = parse_args()
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        targets = list(config.hosts)
        if config.gateway:
            targets.insert(0, config.gateway_ip or "gateway otomatis")
        print("Konfigurasi valid. Target:", ", ".join(targets))
        print("Monitoring belum tersedia tanpa terminal interaktif.")
        return 0
    try:
        print(run(config))
    except KeyboardInterrupt:
        return 130
    except curses.error:
        print("Terminal tidak mendukung tampilan curses.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
