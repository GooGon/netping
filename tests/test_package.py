from io import BytesIO
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from build import archive, build
from install import install
from uninstall import uninstall


class PackageTests(unittest.TestCase):
    def test_reproducible_sources_and_license(self):
        data = archive()
        self.assertEqual(data, archive())
        self.assertTrue(data.startswith(b"#!/usr/bin/python3 -B\n"))
        with ZipFile(BytesIO(data)) as package:
            expected = {str(p.relative_to("src")) for p in Path("src/netping").rglob("*.py")}
            self.assertEqual(set(package.namelist()), expected | {"__main__.py", "LICENSE"})
            self.assertEqual(package.read("LICENSE"), Path("LICENSE").read_bytes())
            self.assertIsNone(package.testzip())

    def test_standalone_install_and_conflict(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory(dir="."))).resolve()
        package = root / "dist" / "netping.pyz"
        folder = root / "bin"
        with patch("build.PACKAGE", package), patch("install.PACKAGE", package):
            build()
            build()
            exe = install(folder)
            with self.assertRaises(FileExistsError):
                install(folder)
            env = os.environ.copy()
            env.pop("PYTHONPATH", None)
            for args, expected in ((["--version"], "netping 1.0.0"),
                                   (["--help"], "--scale"),
                                   (["--ascii", "example.org"], "example.org")):
                result = subprocess.run([sys.executable, "-B", exe, *args], env=env,
                                        capture_output=True, text=True, cwd=root, timeout=5)
                self.assertEqual(result.returncode, 0)
                self.assertIn(expected, result.stdout)
            uninstall(folder)
            self.assertFalse(exe.exists())
            exe.write_text("foreign file")
            with self.assertRaises(ValueError):
                uninstall(folder)
            self.assertEqual(exe.read_text(), "foreign file")
