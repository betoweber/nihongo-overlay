import json
import os
import shutil
import ssl
import sys
import tempfile
import threading
import time
from pathlib import Path

_BASE = {"win32": Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData/Local")),
         "darwin": Path.home() / "Library/Application Support"}.get(
             sys.platform, Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share"))
DATA = Path(os.environ.get("YOMIBENTO_DATA") or _BASE / "yomibento")
DICTIONARY = Path(os.environ.get("YOMIBENTO_DICTIONARY", DATA / "dictionary.sqlite"))
# Where the pronunciation voice is: beside the data, or inside the server's image.
VOICE = Path(os.environ.get("YOMIBENTO_VOICE") or DATA)
STUDY = DATA / "study.sqlite"
CONFIG = DATA / "config.json"
# Shared with the overlay, see docs/architecture.md.
INBOX = DATA / "inbox.jsonl"
SAVED = DATA / "saved.txt"
# Where install.py puts the overlay.
OVERLAY = {"win32": DATA / "bin/yomibento.exe",
           "darwin": Path.home() / "Applications/Yomibento.app/Contents/MacOS/yomibento"}.get(sys.platform, DATA / "bin/yomibento")
PORT = int(os.environ.get("YOMIBENTO_PORT", "8777"))
WEB = Path(__file__).parent / "web"

DEFAULTS = {"level": "", "sync_url": "", "sync_password": "", "theme": "grape", "language": "en", "updates": "ask"}
LEVELS = ("beginner", "intermediate", "advanced", "fluent")
THEMES = ("grape", "tako", "matcha", "milk", "plain")  # their colours are in web/app.css
UPDATES = ("auto", "ask", "off")  # new versions: install them, say so, do not look
LANGUAGES = ("en", "pt")  # what the app speaks; Portuguese is in web/pt.js


def plasma():
    return sys.platform == "linux" and "KDE" in os.environ.get("XDG_CURRENT_DESKTOP", "")


def gnome():
    return sys.platform == "linux" and "GNOME" in os.environ.get("XDG_CURRENT_DESKTOP", "")


def overlay_program():
    """The installed overlay, or None."""
    return str(OVERLAY) if OVERLAY.is_file() else shutil.which("yomibento")


def trust():
    """Who to believe about HTTPS. Python from elsewhere may not find the system's certificates, so it brings some."""
    context = ssl.create_default_context()
    try:
        import certifi
    except ImportError:
        try:
            from pip._vendor import certifi
        except ImportError:
            return context
    context.load_verify_locations(certifi.where())
    return context


_using = threading.RLock()


def write(path, text):
    """Replace a file in one step, readable by its owner only."""
    path.parent.mkdir(parents=True, exist_ok=True)
    number, part = tempfile.mkstemp(".tmp", path.name + ".", path.parent)
    with open(number, "w", encoding="utf-8", newline="\n") as out:
        out.write(text)
    for left in range(20, -1, -1):
        try:
            return os.replace(part, path)
        except PermissionError:  # on Windows, while someone is reading the old one
            if not left:
                raise
            time.sleep(0.05)


def load():
    try:
        with _using:
            return DEFAULTS | json.loads(CONFIG.read_text("utf-8"))
    except (FileNotFoundError, ValueError, TypeError):
        return dict(DEFAULTS)


def theme(settings):
    """The chosen theme, or the usual one when there is no such theme."""
    return settings["theme"] if settings["theme"] in THEMES else DEFAULTS["theme"]


def language(settings):
    """The chosen language, or English when there is no such language."""
    return settings["language"] if settings["language"] in LANGUAGES else DEFAULTS["language"]


def words():
    """The Portuguese of web/pt.js, or nothing in English: for what is said outside the pages."""
    if language(load()) != "pt":
        return {}
    text = (WEB / "pt.js").read_text("utf-8")
    return json.loads(text[text.index("{"):text.rindex("}") + 1])


def save(changes):
    with _using:
        write(CONFIG, json.dumps(load() | changes, indent=2))
