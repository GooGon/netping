"""Antarmuka baris perintah NetPing."""

import argparse
from pathlib import Path
from typing import Sequence

from . import __version__
from .config import Config


def csv_path(value: str) -> Path:
    if not value.strip() or not Path(value).name or Path(value).name == "..":
        raise argparse.ArgumentTypeError("berikan nama file CSV")
    return Path(value)


def parse_args(argv: Sequence[str] | None = None) -> Config:
    parser = argparse.ArgumentParser(
        prog="netping", allow_abbrev=False,
        description="NetPing | Tahap 2 hanya memvalidasi konfigurasi monitoring.",
        epilog="Tanpa target: gateway dinamis, 1.1.1.1 dan 8.8.8.8.",
    )
    parser.add_argument("hosts", nargs="*", metavar="HOST", help="alamat IP atau hostname")
    parser.add_argument("-V", "--version", action="version", version=f"netping {__version__}")
    parser.add_argument("-g", "--gateway", action="store_true", help="sertakan gateway lokal")
    parser.add_argument("--gateway-ip", metavar="IP", help="gunakan gateway manual")
    defaults = Config()
    for option, short, kind, label in (
        ("interval", ["-i"], float, "interval ping (detik)"),
        ("timeout", ["-t"], float, "batas waktu ping (detik)"),
        ("history", [], int, "jumlah sampel grafik"),
        ("offline_after", [], int, "ambang gagal berurutan"),
    ):
        parser.add_argument(*short, "--" + option.replace("_", "-"), type=kind,
                            default=getattr(defaults, option), metavar="N",
                            help=label + " (default %(default)s)")
    parser.add_argument("--csv", type=csv_path, metavar="FILE", help="tujuan log CSV")
    parser.add_argument("--no-color", action="store_true", help="tanpa warna")
    parser.add_argument("--ascii", action="store_true", help="grafik ASCII")
    group = parser.add_mutually_exclusive_group()
    for family in (4, 6):
        group.add_argument(f"-{family}", dest="family", action="store_const",
                           const=family, default=0, help=f"hanya IPv{family}")
    args = parser.parse_intermixed_args(argv)
    args.hosts = tuple(args.hosts)
    try:
        return Config(**vars(args))
    except ValueError as exc:
        parser.error(str(exc))
