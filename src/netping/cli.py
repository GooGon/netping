"""NetPing command-line interface."""

import argparse
from pathlib import Path
from typing import Sequence

from . import __version__
from .config import Config


def csv_path(value: str) -> Path:
    if not value.strip() or not Path(value).name or Path(value).name == "..":
        raise argparse.ArgumentTypeError("specify a CSV file name")
    return Path(value)


def parse_args(argv: Sequence[str] | None = None) -> Config:
    parser = argparse.ArgumentParser(
        prog="netping", allow_abbrev=False,
        description="Monitor network latency and packet loss in an interactive terminal.",
        epilog="Default targets: the detected gateway, 1.1.1.1, and 8.8.8.8.",
    )
    parser.add_argument("hosts", nargs="*", metavar="HOST", help="IP address or hostname")
    parser.add_argument("-V", "--version", action="version", version=f"netping {__version__}")
    parser.add_argument("-g", "--gateway", action="store_true", help="include the default gateway")
    parser.add_argument("--gateway-ip", metavar="IP", help="use the specified gateway address")
    defaults = Config()
    for option, short, kind, label in (
        ("interval", ["-i"], float, "probe interval in seconds"),
        ("timeout", ["-t"], float, "ping timeout in seconds"),
        ("history", [], int, "number of history samples per target"),
        ("offline_after", [], int, "consecutive eligible failures before OFFLINE"),
    ):
        parser.add_argument(*short, "--" + option.replace("_", "-"), type=kind,
                            default=getattr(defaults, option), metavar="N",
                            help=label + " (default %(default)s)")
    parser.add_argument("--scale", type=float, default=defaults.scale, metavar="MS",
                        help="upper limit of the RTT graph in milliseconds (default %(default)g)")
    parser.add_argument("--csv", type=csv_path, metavar="FILE", help="append probe results to a CSV file")
    parser.add_argument("--no-color", action="store_true", help="disable colors")
    parser.add_argument("--ascii", action="store_true", help="use ASCII sparklines")
    group = parser.add_mutually_exclusive_group()
    for family in (4, 6):
        group.add_argument(f"-{family}", dest="family", action="store_const",
                           const=family, default=0, help=f"use IPv{family} only")
    args = parser.parse_intermixed_args(argv)
    args.hosts = tuple(args.hosts)
    try:
        return Config(**vars(args))
    except ValueError as exc:
        parser.error(str(exc))
