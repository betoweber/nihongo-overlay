"""What is set on this computer and not in Study's files: everything about the overlay, and what starts with the computer.

The overlay knows its own settings and is asked (`ukiwa setting`, `ukiwa program`), so there is one copy. Study's own start is a file in the desktop's autostart folder on Linux, the Run key on
Windows, a launch agent on macOS.
"""
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

from . import before, config

WAIT = config.DATA / "shortcut.wait"
INTRO = config.DATA / "intro.wait"
PLACE = config.DATA / "study.open"
NAME = "Ukiwa Study"
VALUE = "Yomibento Study"  # in the Run key: its first name, so that an update finds what was set before it
LABEL = "io.github.betoweber.yomibento-study"
RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
# Where Task Manager notes what it switched off: an odd first byte.
APPROVED = r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"


def _overlay(*words):
    """What the overlay answers and whether it did what was asked. Nothing without it, or from one older than 0.1.1."""
    program = config.overlay_program()
    if not program:
        return "", False
    hidden = {"creationflags": subprocess.CREATE_NO_WINDOW} if sys.platform == "win32" else {}
    try:
        done = subprocess.run([program, *words], stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", timeout=15, check=False, **hidden)
    except (OSError, subprocess.SubprocessError):
        return "", False
    return done.stdout.strip(), done.returncode == 0


def _entry():
    if sys.platform == "darwin":
        return Path.home() / f"Library/LaunchAgents/{LABEL}.plist"
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "autostart/yomibento-study.desktop"


def study():
    """Whether Study opens with the computer."""
    if sys.platform == "win32":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN) as run:
                winreg.QueryValueEx(run, VALUE)
        except FileNotFoundError:
            return False
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, APPROVED) as approved:
                return not winreg.QueryValueEx(approved, VALUE)[0][0] & 1
        except (FileNotFoundError, IndexError):
            return True
    try:
        text = _entry().read_text("utf-8")
    except (OSError, ValueError):
        return False
    return "Hidden=true" not in text and "X-GNOME-Autostart-enabled=false" not in text


def set_study(on):
    """Says whether it was done."""
    try:
        if sys.platform == "win32":
            _windows(on)
        elif not on:
            _entry().unlink(missing_ok=True)
        elif sys.platform == "darwin":
            app = Path.home() / f"Applications/{NAME}.app"
            _entry().parent.mkdir(parents=True, exist_ok=True)
            _entry().write_text(
                '<?xml version="1.0" encoding="UTF-8"?>\n<plist version="1.0"><dict>'
                f"<key>Label</key><string>{LABEL}</string><key>RunAtLoad</key><true/>"
                f"<key>ProgramArguments</key><array><string>/usr/bin/open</string><string>{app}</string></array></dict></plist>\n", "utf-8")
        else:
            _entry().parent.mkdir(parents=True, exist_ok=True)
            _entry().write_text(f'[Desktop Entry]\nType=Application\nName={NAME}\nExec="{sys.executable}" -m ukiwa study\n{before.MARKS[0]}\n', "utf-8")
    except OSError as error:
        print("startup:", repr(error), flush=True)
    return study() == on


def _windows(on):
    import winreg
    changes = [(APPROVED, None), (RUN, f'"{Path(sys.executable).with_name("pythonw.exe")}" -m ukiwa study' if on else None)]
    for place, value in changes:
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, place, 0, winreg.KEY_SET_VALUE) as key:
            if value:
                winreg.SetValueEx(key, VALUE, 0, winreg.REG_SZ, value)
            else:
                try:
                    winreg.DeleteValue(key, VALUE)
                except FileNotFoundError:
                    pass


def renew():
    """After an update from before 0.3.1: what starts with the computer gets today's names and places."""
    mac = sys.platform == "darwin"
    if sys.platform == "win32":
        return _renew_windows()
    for path in (_entry(), _entry().with_name("io.github.betoweber.yomibento.plist" if mac else "yomibento.desktop")):
        try:
            text = path.read_text("utf-8")
            new = (text.replace("Applications/Yomibento", "Applications/Ukiwa") if mac else
                   _renewed(re.sub("^Name=Yomibento", "Name=Ukiwa", text, flags=re.M)).replace(before.MARKS[1], before.MARKS[0]))
            if new != text and (mac or any(mark in text for mark in before.MARKS)):
                path.write_text(new, "utf-8")
        except (OSError, ValueError):
            pass


def _renewed(command):
    """What was started until 0.3.0, by today's names."""
    return re.sub(r"([\\/]bin[\\/])yomibento(?=(\.exe)?\" background)", r"\1ukiwa", command).replace(" -m yomibento study", " -m ukiwa study")


def _renew_windows():
    import winreg
    for name in (VALUE, "Yomibento"):  # Study's and the overlay's (overlay/native/shell_win.c)
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN, 0, winreg.KEY_QUERY_VALUE | winreg.KEY_SET_VALUE) as run:
                was = winreg.QueryValueEx(run, name)[0]
                if _renewed(was) != was:
                    winreg.SetValueEx(run, name, 0, winreg.REG_SZ, _renewed(was))
        except OSError:
            pass


def read_like(level):
    """The strip over the game gives as much help with reading as the level chosen in Study."""
    if config.OVERLAY.is_file():
        _overlay("setting", "reading", {"beginner": "romaji", "intermediate": "kana", "advanced": "none"}[level])


def listen(on):
    """While the page waits for a new shortcut, the overlay leaves the old one to it (docs/architecture.md)."""
    if on:
        config.write(WAIT, str(int(time.time() * 1000)))
    else:
        WAIT.unlink(missing_ok=True)


def pressed():
    try:
        return "pressed" in WAIT.read_text("utf-8")
    except (OSError, ValueError):
        return False


def place():
    """The page that the overlay opened Study for, once. An old one is from when Study did not open."""
    try:
        written = PLACE.stat().st_mtime
        page = PLACE.read_text("utf-8").strip()
        PLACE.unlink()
    except (OSError, ValueError):
        return ""
    return page if re.fullmatch(r"[a-z/]{1,40}", page) and time.time() - written < 60 else ""


def introduce(on):
    """The introduction begins or ends. While it goes on the overlay runs and says how far one came (docs/architecture.md)."""
    if not on:
        if INTRO.exists():
            INTRO.unlink(missing_ok=True)
            _overlay("close")
        return
    config.write(INTRO, str(int(time.time() * 1000)))
    program = config.overlay_program()
    if not program:
        return
    command = [program, "background"]
    if sys.platform == "darwin" and not _overlay("close")[1]:
        # By itself, and not as a part of Study: macOS asks for each app whether it may see the screen.
        command = ["/usr/bin/open", "-g", str(Path(program).parents[2]), "--args", "background"]
    try:
        subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError as error:
        print("startup:", repr(error), flush=True)


def introduced():
    """What the overlay did last: ready, taken (somebody else has the shortcut), line, word, nothing or closed."""
    try:
        return INTRO.read_text("utf-8").partition(" ")[2]
    except (OSError, ValueError):
        return ""


STRIP = ("key", "startup", "reading", "translation", "size", "ground")


def _asked(*words):
    """What the overlay answers in JSON, and whether it did what was asked. None without one that can."""
    told, done = _overlay(*words)
    try:
        return json.loads(told), done
    except ValueError:
        return None, False


def facts():
    """`overlay` is what the strip is set to (docs/architecture.md), None without an overlay. Its `listens` is who has the
    shortcut: the desktop, the overlay ("ours") or nobody until it is set up by hand ("unbound")."""
    return {"overlay": _asked("setting")[0], "study": study()}


def change(name, value):
    """One of STRIP, or `study` for Study's own start. The facts, and whether it was done."""
    if name == "study":
        done = set_study(value)
        return facts() | {"done": done}
    told, done = _asked("setting", name, {True: "on", False: "off"}.get(value, value))
    return {"overlay": told, "study": study(), "done": done}


def programs():
    """What is chosen for each program, those with a choice first, then those that are open."""
    return _asked("program")[0] or []


def change_program(program, to):
    """`to`: open, never, pause or run."""
    told, done = _asked("program", program, to)
    return {"programs": told or [], "done": done}
