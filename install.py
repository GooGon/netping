"""Install the verified build without replacing existing files."""

import os
from pathlib import Path

from build import PACKAGE, archive


def install(directory: Path) -> Path:
    if PACKAGE.is_symlink() or PACKAGE.parent.is_symlink():
        raise ValueError("Unexpected build link")
    data = PACKAGE.read_bytes()
    if data != archive():
        raise ValueError("Rebuild the package from this source tree first")
    directory.mkdir(parents=True, exist_ok=True)
    if directory.is_symlink():
        raise ValueError("Unexpected destination link")
    target = directory / "netping"
    with open(target, "xb", opener=lambda path, flags: os.open(path, flags, 0o755)) as out:
        out.write(data)
    return target


if __name__ == "__main__":
    try:
        install(Path.home() / ".local" / "bin")
    except (OSError, ValueError) as exc:
        raise SystemExit(f"Installation stopped: {exc}") from None
    print("Installed ~/.local/bin/netping")
