import os
from pathlib import Path
from shutil import copytree, make_archive


def build(source, install=False):
    make_archive("dist/tool", "zip", source)
    if install:
        target = Path("local/tool")
        if os.path.lexists(target):
            raise FileExistsError(target)
        copytree(source, target)
