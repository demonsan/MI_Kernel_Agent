#!/usr/bin/env python3
"""Normalise every text file in the skill payload to UTF-8 without BOM and LF line endings."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEXT_EXT = {".md", ".sh", ".py", ".txt", ".yaml", ".yml", ".json", ".cpp", ".c", ".h"}
changed = 0
for dirpath, dirnames, filenames in os.walk(ROOT):
    if any(p in dirpath for p in (".git", "runtime")):
        continue
    for fn in filenames:
        if os.path.splitext(fn)[1].lower() not in TEXT_EXT and fn != "README.md":
            continue
        path = os.path.join(dirpath, fn)
        try:
            raw = open(path, "rb").read()
        except OSError:
            continue
        new = raw
        if new.startswith(b"\xef\xbb\xbf"):
            new = new[3:]
        new = new.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
        if new != raw:
            open(path, "wb").write(new)
            changed += 1
            print("normalised", os.path.relpath(path, ROOT))
print("files changed:", changed)
