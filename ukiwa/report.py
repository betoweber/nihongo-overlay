"""What the overlay hands over when somebody reports a problem: the text it read, and a picture of the game's window.

Both are taken off the disk at once and kept in memory. They leave this computer only when the person presses the button
on the page: then what the page shows goes to a small receiver (deploy/reports), which opens an issue in a private repository.
"""
import json
import os
import re
import struct
import sys
import time
import urllib.error
import urllib.request
import uuid
import zlib
from pathlib import Path

from . import before, config, update

# UKIWA_REPORTS is for the tests: another address, or "off".
RECEIVER = os.environ.get("UKIWA_REPORTS") or "https://yomibento-reports.pages.dev/report"
SYSTEM = {"linux": "Linux", "win32": "Windows", "darwin": "macOS"}.get(sys.platform, sys.platform)

FILE = config.DATA / "report.json"
PICTURE = re.compile(r"(?:ukiwa|yomibento)-report-\d+\.rgba")


def png(rgba, width, height, part):
    """The `part` (x, y, width, height) of a picture, as a PNG without transparency."""
    left, top, w, h = part
    rows = []
    for y in range(top, top + h):
        start = (y * width + left) * 4
        row = bytearray(rgba[start:start + w * 4])
        del row[3::4]
        rows.append(b"\0" + row)

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">2I5B", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(b"".join(rows), 1)) + chunk(b"IEND", b""))


def take():
    """The report that waits, as ({text, translation}, picture or None), or None. Nothing of it stays on the disk."""
    if not FILE.exists():
        return None
    try:
        told = json.loads(FILE.read_text("utf-8"))
    except (OSError, ValueError):
        told = None
    FILE.unlink(missing_ok=True)
    if not isinstance(told, dict):
        return None
    about, picture = {key: str(told.get(key, ""))[:4000] for key in ("text", "translation")} | {"whole": False}, None
    image = Path(str(told.get("image", "")))
    try:
        if not PICTURE.fullmatch(image.name):
            raise ValueError
        width, height, part = int(told["width"]), int(told["height"]), [int(n) for n in told["part"]]
        rgba = image.read_bytes()
        x, y, w, h = part
        if len(rgba) == width * height * 4 and x >= 0 and y >= 0 and w > 0 and h > 0 and x + w <= width and y + h <= height:
            picture = png(rgba, width, height, part)
            about["whole"] = part == [0, 0, width, height]
    except (OSError, ValueError, KeyError, TypeError):
        pass
    if PICTURE.fullmatch(image.name):
        try:
            image.unlink(missing_ok=True)
        except OSError:
            pass
    about["id"] = uuid.uuid4().hex
    # An old one is from when Study did not open.
    return (about, picture) if time.time() - float(told.get("at", 0)) < 600 else None


def send(told):
    """Passes on what the page shows. Gives the status: 201 when it arrived, 0 when nobody answered."""
    about = {name: str(told.get(name) or "") for name in ("kind", "japanese", "translation", "more", "picture")}
    body = json.dumps(about | {"version": update.VERSION, "system": SYSTEM}).encode()
    request = urllib.request.Request(RECEIVER, body, {"Content-Type": "application/json", "User-Agent": "ukiwa"} | before.HEADERS)
    try:
        with urllib.request.urlopen(request, timeout=40, context=config.trust() if RECEIVER.startswith("https:") else None) as answer:
            return answer.status
    except urllib.error.HTTPError as e:
        return e.code
    except (OSError, ValueError):
        return 0
