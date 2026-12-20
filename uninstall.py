"""Remove only a local executable identical to this NetPing version."""

from pathlib import Path

from build import archive


def uninstall(directory: Path) -> None:
    target = directory / "netping"
    if directory.is_symlink() or target.is_symlink() or not target.is_file():
        raise ValueError("Expected a regular NetPing executable")
    data = archive()
    if target.stat().st_size != len(data) or target.read_bytes() != data:
        raise ValueError("File does not match this NetPing build")
    target.unlink()


if __name__ == "__main__":
    try:
        uninstall(Path.home() / ".local" / "bin")
    except (OSError, ValueError) as exc:
        raise SystemExit(f"Uninstall stopped: {exc}") from None
    print("Removed ~/.local/bin/netping")
