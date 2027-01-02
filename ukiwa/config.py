import json
import os
import shutil
import ssl
import sys
import tempfile
import threading
import time
from pathlib import Path

from . import before  # noqa: F401  (first: it reads the variables)

_BASE = {"win32": Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData/Local")),
         "darwin": Path.home() / "Library/Application Support"}.get(
             sys.platform, Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share"))
DATA = Path(os.environ.get("UKIWA_DATA") or _BASE / "yomibento")  # its first name: before.py
DICTIONARY = Path(os.environ.get("UKIWA_DICTIONARY", DATA / "dictionary.sqlite"))
# Where the pronunciation voice is: beside the data, or inside the server's image.
VOICE = Path(os.environ.get("UKIWA_VOICE") or DATA)
STUDY = DATA / "study.sqlite"
CONFIG = DATA / "config.json"
# Shared with the overlay, see docs/architecture.md.
SHARED = DATA / "shared.json"
INBOX = DATA / "inbox.jsonl"
SAVED = DATA / "saved.txt"
# Where install.py puts the overlay.
OVERLAY = {"win32": DATA / "bin/ukiwa.exe",
           "darwin": Path.home() / "Applications/Ukiwa.app/Contents/MacOS/ukiwa"}.get(sys.platform, DATA / "bin/ukiwa")
PORT = int(os.environ.get("UKIWA_PORT", "8777"))
WEB = Path(__file__).parent / "web"

DEFAULTS = {"level": "", "sync_url": "", "sync_password": "", "theme": "grape", "appearance": "auto", "language": "en", "voice": "jf_alpha", "updates": "ask"}
LEVELS = ("beginner", "intermediate", "advanced")  # how much help: web/levels.js
THEMES = ("grape", "tako", "matcha", "milk", "plain")  # their colours are in web/app.css
APPEARANCES = ("auto", "light", "dark")  # of Study's pages; auto: like the system
UPDATES = ("auto", "ask", "off")  # new versions: install them, say so, do not look
LANGUAGES = ("en", "pt")  # what the app speaks; Portuguese is in web/pt.js
# Who says the words: Kokoro's Japanese voices, four women (jf) and its one man (jm).
VOICES = ("jf_alpha", "jf_gongitsune", "jf_nezumi", "jf_tebukuro", "jm_kumo")
# Chosen once for everywhere. All of them go to the online copy and back; the theme and the language are in
# shared.json, so that the overlay has them too. Each has `<name>_at`, when it was chosen (ms).
CHOICES = {"theme": THEMES, "appearance": APPEARANCES, "language": LANGUAGES, "level": ("", *LEVELS), "voice": VOICES}
WITH_OVERLAY = ("theme", "language")
# What could be chosen before, and what is nearest to it now.
BEFORE = {"level": {"fluent": "advanced"}}  # until 0.3.0; it changed nothing that "advanced" does not


def plasma():
    return sys.platform == "linux" and "KDE" in os.environ.get("XDG_CURRENT_DESKTOP", "")


def gnome():
    return sys.platform == "linux" and "GNOME" in os.environ.get("XDG_CURRENT_DESKTOP", "")


def overlay_program():
    """The installed overlay, or None."""
    return str(OVERLAY) if OVERLAY.is_file() else shutil.which("ukiwa")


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


def _read(path):
    try:
        found = json.loads(path.read_text("utf-8"))
        return found if isinstance(found, dict) else {}
    except (FileNotFoundError, ValueError):
        return {}


def load():
    with _using:
        return DEFAULTS | _read(CONFIG) | _read(SHARED)


def _at(settings, name):
    at = settings.get(name + "_at", 0)
    return at if type(at) is int else 0


def choices():
    """{name: [value, when it was chosen]}, for the other side."""
    settings = load()
    return {name: [chosen(settings, name), _at(settings, name)] for name in CHOICES}


def take(given):
    """Keep what the other side chose later than this one. Says whether anything changed."""
    with _using:
        mine, changes = load(), {}
        for name, known in CHOICES.items():
            value, at = (given or {}).get(name) or (None, 0)
            value = nearest(name, value)
            if type(at) is int and at > _at(mine, name) and value in known:
                changes |= {name: value, name + "_at": at}
        if changes:
            _keep(changes)
        return bool(changes)


def adopt(hosted):
    """Versions before 0.1.1 kept a theme and a language in each program, without saying when they were chosen.
    Of those, what was chosen in Study counts before the overlay's, and this computer's before the online copy's."""
    with _using:
        mine, shared, overlay, changes = _read(CONFIG), _read(SHARED), _read(DATA / "overlay.json"), {}
        for name, known in CHOICES.items():
            there = shared if name in WITH_OVERLAY else mine
            found = [(_at(there, name), there.get(name))]
            if name + "_at" not in mine:
                found.append((1 if hosted else 3, mine.get(name)))
            if name in WITH_OVERLAY:
                found.append((2, overlay.get(name)))
            at, value = max(((at, value) for at, value in found if value in known and value != DEFAULTS[name] or at > 3), default=(0, None))
            if at > _at(there, name):
                changes |= {name: value, name + "_at": at}
        if changes or any(name in mine for name in WITH_OVERLAY):
            _keep(changes)


def chosen(settings, name):
    """One of the CHOICES, or the usual one when what is there is not among them."""
    value = nearest(name, settings[name])
    return value if value in CHOICES[name] else DEFAULTS[name]


def nearest(name, value):
    return BEFORE.get(name, {}).get(value, value) if isinstance(value, str) else value


def words():
    """The Portuguese of web/pt.js, or nothing in English: for what is said outside the pages."""
    if chosen(load(), "language") != "pt":
        return {}
    text = (WEB / "pt.js").read_text("utf-8")
    return json.loads(text[text.index("{"):text.rindex("}") + 1])


def save(changes):
    """Change settings here. A choice says when, and is always newer than the one before, whatever the clock says."""
    with _using:
        mine = load()
        now = int(time.time() * 1000)
        _keep(changes | {name + "_at": max(now, _at(mine, name) + 1) for name in CHOICES if name in changes})


def _keep(changes):
    ours = {key for name in WITH_OVERLAY for key in (name, name + "_at")}
    settings = load() | changes
    write(SHARED, json.dumps({key: settings[key] for key in sorted(ours & settings.keys())}, indent=2))
    write(CONFIG, json.dumps({key: value for key, value in settings.items() if key not in ours}, indent=2))
