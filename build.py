"""Build a reproducible, self-contained NetPing zipapp from Python sources."""

from io import BytesIO
import os
from pathlib import Path
import zipapp
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent
PACKAGE = ROOT / "dist" / "netping.pyz"
ENTRY = b"from netping.__main__ import main\nraise SystemExit(main())\n"


def archive() -> bytes:
    source = ROOT / "src"
    payload = BytesIO()
    with ZipFile(payload, "w") as z:
        z.writestr(ZipInfo("__main__.py"), ENTRY)
        z.writestr(ZipInfo("LICENSE"), (ROOT / "LICENSE").read_bytes())
        for path in sorted((source / "netping").rglob("*.py")):
            if path.is_symlink() or not path.resolve().is_relative_to(source):
                raise ValueError("Unexpected source link")
            z.writestr(ZipInfo(path.relative_to(source).as_posix()), path.read_bytes())
    payload.seek(0)
    output = BytesIO()
    zipapp.create_archive(payload, output, interpreter="/usr/bin/python3 -B")
    return output.getvalue()


def build():
    if PACKAGE.parent.is_symlink() or PACKAGE.is_symlink():
        raise ValueError("Unexpected output link")
    PACKAGE.parent.mkdir(exist_ok=True)
    data = archive()
    if PACKAGE.exists():
        if PACKAGE.read_bytes() == data:
            return
        with ZipFile(PACKAGE) as old:
            if old.read("__main__.py") != ENTRY:
                raise ValueError("Output belongs to another application")
    temp = PACKAGE.with_suffix(".pyz.tmp")
    with open(temp, "xb", opener=lambda path, flags: os.open(path, flags, 0o755)) as out:
        out.write(data)
    temp.replace(PACKAGE)


if __name__ == "__main__":
    build()
    print("dist/netping.pyz")
