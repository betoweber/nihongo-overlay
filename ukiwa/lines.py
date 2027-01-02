"""Takes the lines read in games apart into words, with the overlay's own reader.

The words are kept with the line, so the online copy, which has no overlay, shows them too.
"""
import json
import subprocess
import sys

from . import config

# Kept with the words: a line taken apart by an older version is done again.
VERSION = 2


def rows(text):
    """The letters of each row of a text. Spaces, marks and ー come and go from one reading of the screen to the next."""
    return [row for row in ("".join(c for c in line if c.isalnum() and c != "ー") for line in text.splitlines()) if row]


def holds(long, short):
    """Whether the rows of `short` stand together among those of `long`. A word or two may be anywhere, and says nothing."""
    if "".join(long) == "".join(short):
        return True
    n = len(short)
    return sum(map(len, short)) >= 8 and any(long[i:i + n] == short for i in range(len(long) - n + 1))


def _run(command, text):
    hidden = {"creationflags": subprocess.CREATE_NO_WINDOW} if sys.platform == "win32" else {}
    return subprocess.run(command, input=text, capture_output=True, text=True, encoding="utf-8", timeout=120, check=False, **hidden).stdout


def _word(w, portuguese):
    if w.get("plain"):
        return {"surface": w["surface"]}
    both = lambda note: [note, portuguese.get(note, note)] if note else None
    return {"surface": w["surface"], "kana": w["kana"], "romaji": w["romaji"], "base": w["base"], "type": w["type"], "note": both(w["note"]),
            "parts": [[p["text"], both(p["note"])] for p in w["parts"]],
            "ladder": [[r["form"], r["ending"], both(r["rule"]), r["meaning"]] for r in w.get("ladder", [])], "entries": [e["id"] for e in w["entries"]]}


def split(texts):
    """The words of each text, None where there are none to be had."""
    program = config.overlay_program()
    if not program or not texts:
        return [None] * len(texts)
    asked = "".join(json.dumps({"id": i, "op": "analyze", "text": text, "translate": False}, ensure_ascii=False) + "\n" for i, text in enumerate(texts))
    found = {}
    for row in _run([program, "worker"], asked).splitlines():
        event = json.loads(row)
        if event.get("event") == "line":
            found[event["id"]] = event["line"]["words"]
    notes = sorted({note for words in found.values() for w in words if not w.get("plain")
                    for note in (w["note"], *(p["note"] for p in w["parts"]), *(r["rule"] for r in w.get("ladder", []))) if note and "\n" not in note})
    said = _run([program, "portuguese"], "\n".join(notes)).splitlines() if notes else []
    portuguese = dict(zip(notes, said)) if len(said) == len(notes) else {}
    return [[_word(w, portuguese) for w in found[i]] if i in found else None for i in range(len(texts))]
