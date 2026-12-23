"""Copies the license texts of Python and the bundled packages into the folder given as argument."""
import importlib.metadata as metadata
import os
import shutil
import sys

PACKAGES = ("customtkinter", "darkdetect", "openrgb-python", "packaging", "pyinstaller")

target = sys.argv[1]
shutil.rmtree(target, ignore_errors=True)
os.makedirs(target)
shutil.copy(os.path.join(sys.base_prefix, "LICENSE.txt"), os.path.join(target, "Python.txt"))
for package in PACKAGES:
    files = [f for f in metadata.files(package) or [] if ".dist-info" in str(f)
             and f.name.upper().startswith(("LICENSE", "LICENCE", "COPYING"))]
    if not files:
        sys.exit(f"No license text found for {package}")
    for f in files:
        name = package if len(files) == 1 else f"{package}-{f.name}"
        shutil.copy(f.locate(), os.path.join(target, name.removesuffix(".txt") + ".txt"))
