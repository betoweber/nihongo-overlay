"""yomibento [study] | say WORD | serve | host | reopen

study  open the app; everything ends when its window closes (the default)
say    pronounce a Japanese word and end; the overlay's loudspeaker does this
serve  only the server, for this computer
host   the online copy, behind YOMIBENTO_PASSWORD
check  whether an online copy can become this version; the version before it asks (online.py)
reopen study again after an update, in the page that is still open if there is one
"""
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

from . import config

NAME = "Ukiwa Study"
IDLE = int(os.environ.get("YOMIBENTO_IDLE", "180"))  # seconds without a page before a server with no window of its own ends
URL = f"http://127.0.0.1:{config.PORT}/"


def say(text, **values):
    text = config.words().get(text, text).format(**values)
    print(text, flush=True)
    if shutil.which("notify-send"):
        subprocess.run(["notify-send", "-a", NAME, NAME, text], check=False)


def browser():
    """A Chromium-family browser that can show the app without tabs and address bar, or None."""
    if sys.platform == "win32":
        folders = [os.environ.get(v) for v in ("PROGRAMFILES(X86)", "PROGRAMFILES", "LOCALAPPDATA")]
        places = [Path(f) / p for p in ("Microsoft/Edge/Application/msedge.exe", "Google/Chrome/Application/chrome.exe",
                                        "Chromium/Application/chrome.exe", "BraveSoftware/Brave-Browser/Application/brave.exe")
                  for f in folders if f]
    elif sys.platform == "darwin":
        places = [root / f"{app}.app/Contents/MacOS/{app}" for app in ("Google Chrome", "Microsoft Edge", "Chromium", "Brave Browser")
                  for root in (Path("/Applications"), Path.home() / "Applications")]
    else:
        names = ("microsoft-edge", "microsoft-edge-stable", "google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
                 "brave-browser", "brave", "com.microsoft.Edge", "com.google.Chrome", "org.chromium.Chromium", "com.brave.Browser")
        path = os.pathsep.join([os.environ.get("PATH", ""), "/var/lib/flatpak/exports/bin",
                                str(Path.home() / ".local/share/flatpak/exports/bin")])
        return next(filter(None, (shutil.which(n, path=path) for n in names)), None)
    return next((str(p) for p in places if p.is_file()), None)


def open_window():
    """Open the app. Returns the process to wait for, or None when the window cannot be followed."""
    qml = shutil.which("qml6")
    if config.plasma() and qml:
        # It has a drawing of its own for the small sizes.
        icon = str(config.WEB.parent.parent / "overlay/native/icon.ico")
        view = subprocess.Popen(
            ["yomibento-study", "--qwindowicon", icon, "--qwindowtitle", NAME, str(Path(__file__).parent / "window.qml"), "--", str(config.PORT)],
            executable=qml,
        )
        try:
            if view.wait(3) == 0:
                return view  # opened and closed again already
        except subprocess.TimeoutExpired:
            return view
        # it failed at once: most likely QtWebEngine is missing
    found = browser()
    if found:
        subprocess.Popen([found, "--app=" + URL], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        import webbrowser
        webbrowser.open(URL)
    return None


def raise_window():
    """A Wayland window cannot bring itself forward, so KWin is asked."""
    script = config.DATA / "raise-window.js"
    config.write(script, f'workspace.windowList().filter(w => w.caption === "{NAME}")'
                         '.forEach(w => { w.minimized = false; workspace.activeWindow = w; });')
    scripting = ["qdbus6", "org.kde.KWin", "/Scripting"]
    try:
        # "start" runs what was just loaded; the number loadScript returns can belong to another script.
        for call in (["unloadScript", "yomibento-raise"], ["loadScript", str(script), "yomibento-raise"], ["start"]):
            subprocess.run([*scripting, "org.kde.kwin.Scripting." + call[0], *call[1:]], capture_output=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        pass


class Window:
    """The window that belongs to a running server."""

    def __init__(self, page_stays=False):
        self.page_stays = page_stays  # a browser's page from before an update is about to come back
        self.view, self.lock, self.closed = None, threading.Lock(), False

    def show(self):
        with self.lock:
            if self.view and self.view.poll() is None:
                raise_window()
            elif not self.closed:
                self.view = open_window()

    def run(self, app, server):
        app.show = self.show
        app.seen = time.monotonic()
        for _ in range(40 if self.page_stays else 0):
            if app.listeners or app.stop.wait(0.25):
                break
        if not app.listeners:
            self.show()
        while not app.stop.wait(0.5):
            if self.view:
                if self.view.poll() is not None:
                    break
            elif app.listeners:
                app.seen = time.monotonic()
            elif time.monotonic() - app.seen > IDLE:
                break
        server.shutdown()

    def close(self):
        with self.lock:
            self.closed = True
            if self.view and self.view.poll() is None:
                self.view.terminate()
                try:
                    self.view.wait(5)
                except subprocess.TimeoutExpired:
                    self.view.kill()


def running():
    """A Study is on the port already: show its window."""
    import json
    import urllib.request
    try:
        request = urllib.request.Request(URL + "api/window", b"{}", {"X-Yomibento": "1"})
        with urllib.request.urlopen(request, timeout=10) as answer:
            shown = json.load(answer)["shown"]
    except (OSError, ValueError, KeyError):
        say("Port {port} is taken by another program, so the app cannot start.", port=config.PORT)
        raise SystemExit(1)
    if not shown:  # only a server is running: give it a window
        view = open_window()
        if view:
            view.wait()


def study(again=False):
    if not config.DICTIONARY.exists():
        say("The dictionary is missing. Run the installer first.")
        raise SystemExit(1)
    from .server import serve
    window, app = Window(again), None
    try:
        for left in range(30 if again else 0, -1, -1):  # after an update the old one may still hold the port
            try:
                app = serve(window=window.run)
                break
            except OSError:
                if not left:
                    running()
                    break
                time.sleep(0.5)
    finally:
        followed = window.view is not None
        window.close()
    if app:
        app.updates.finish(page_stays=not followed)


def main():
    command = sys.argv[1] if len(sys.argv) > 1 else "study"
    if command in ("study", "reopen"):
        study(again=command == "reopen")
    elif command == "say" and len(sys.argv) == 3:
        from . import speech
        speech.say(sys.argv[2])
    elif command == "serve":
        from .server import serve
        serve().updates.finish(page_stays=True)
    elif command == "host":
        from . import online
        online.enter()
        from .server import serve
        if serve(hosted=True).follower.ready:
            online.enter()
            raise SystemExit(1)  # it did not work: start again
    elif command == "check":
        from . import online
        online.check(voice="voice" in sys.argv[2:])
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
