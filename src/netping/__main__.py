import curses
import sys

from .cli import parse_args
from .ui.screen import run


def main() -> int:
    config = parse_args()
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        targets = list(config.hosts)
        if config.gateway:
            targets.insert(0, config.gateway_ip or "default gateway")
        print("Configuration valid. Targets:", ", ".join(targets))
        print("Monitoring requires an interactive terminal.")
        return 0
    try:
        print(run(config))
    except KeyboardInterrupt:
        return 130
    except curses.error:
        print("This terminal does not support the curses dashboard.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
