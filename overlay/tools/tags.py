"""Writes overlay/testdata/jmdict-tags.txt: the parts of speech and uses that a dictionary.sqlite holds,
as the reader sends them. A test of the overlay wants a Portuguese version of each.

usage: python3 overlay/tools/tags.py DICTIONARY.sqlite
"""
import json
import sqlite3
import sys
import zlib
from pathlib import Path

db = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True)
names = json.loads(db.execute("SELECT value FROM meta WHERE key='tags'").fetchone()[0])
used = set()
for (data,) in db.execute("SELECT data FROM entries"):
    for sense in json.loads(zlib.decompress(data))["senses"]:
        used.update(sense["pos"], sense["misc"])
target = Path(__file__).parents[1] / "testdata/jmdict-tags.txt"
target.write_text("".join(names.get(tag, tag) + "\n" for tag in sorted(used)), "utf-8")
