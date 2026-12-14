import os
from pathlib import Path
import tempfile
import unittest

from build import build


class BuildTest(unittest.TestCase):
    def test_second_install(self):
        with tempfile.TemporaryDirectory() as folder:
            cwd = Path.cwd()
            try:
                os.chdir(folder)
                for name in ("source", "dist", "local"):
                    Path(name).mkdir()
                text = Path("source/guide.md")
                text.write_text("first")
                build("source", install=True)
                text.write_text("second")
                with self.assertRaises(FileExistsError):
                    build("source", install=True)
                self.assertEqual(Path("local/tool/guide.md").read_text(), "first")
            finally:
                os.chdir(cwd)
