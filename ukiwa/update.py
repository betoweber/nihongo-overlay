"""New versions: asks GitHub whether there is one, and installs it when you say so.

What a package installed is updated by the next package of the same kind, which downloads only what
changed. A copy of the source is not touched: there the page only says that there is a new version.
"""
import hashlib
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

from . import config

HOME = Path(__file__).resolve().parent.parent
PAGE = "https://github.com/betoweber/ukiwa/releases/latest"
# UKIWA_UPDATES is for the tests: another address, or "off".
SOURCE = os.environ.get("UKIWA_UPDATES") or "https://api.github.com/repos/betoweber/ukiwa/releases/latest"
PACKAGE = {"linux": "Ukiwa-x86_64.AppImage", "win32": "Ukiwa-Setup-x86_64.exe"}.get(sys.platform)
TEMPORARY = "ukiwa-update-"
EVERY = 24 * 60 * 60
BREW = "/opt/homebrew/bin/brew"


def _version():
    for name in ("build.txt", "packaging/version.txt"):  # a package, the source
        try:
            return (HOME / name).read_text("utf-8").split()[0]
        except (OSError, IndexError):
            pass
    return ""


VERSION = _version()


def newer(one, other):
    def parts(version):
        return [int(n) for n in re.findall(r"\d+", version)[:3]]
    return parts(one) > parts(other)


def by_itself():
    """Whether this copy came from a package, which knows how to replace it."""
    if not (HOME / "build.txt").is_file():
        return False
    if sys.platform == "darwin":
        return "/Caskroom/" in str(HOME) and os.access(BREW, os.X_OK)
    return bool(PACKAGE)


def overlay_runs():
    if sys.platform == "linux":
        try:
            with socket.socket(socket.AF_UNIX) as s:
                s.settimeout(1)
                s.connect(os.environ.get("XDG_RUNTIME_DIR", "") + "/yomibento.sock")
            return True
        except OSError:
            return False
    ask = ["tasklist", "/NH", "/FI", "IMAGENAME eq ukiwa.exe"] if sys.platform == "win32" else ["pgrep", "-f", str(config.OVERLAY)]
    try:
        said = subprocess.run(ask, capture_output=True, text=True, errors="replace", timeout=10, **_quiet()).stdout
    except (OSError, subprocess.SubprocessError):
        return False
    return "ukiwa.exe" in said if sys.platform == "win32" else bool(said.strip())


def _quiet():
    return {"creationflags": subprocess.CREATE_NO_WINDOW} if sys.platform == "win32" else {}


def _apart(command, **more):
    """Starts something that outlives us."""
    alone = {"creationflags": subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP} if sys.platform == "win32" else {"start_new_session": True}
    return subprocess.Popen([str(c) for c in command], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **alone, **more)


class Updates:
    def __init__(self, tell):
        self.tell = tell  # called after every change
        self.lock = threading.Lock()
        self.asset = self.file = None
        self.state, self.done, self.error, self.latest, self.checked = "idle", 0, "", "", 0
        self.stop = threading.Event()
        self.quit = lambda: None  # ends the server
        self.then = None  # what `finish` does once the server has ended

    def facts(self):
        """state: idle, checking, downloading, ready (downloaded, for later), installing, restarting or failed."""
        return {"version": VERSION, "latest": self.latest if newer(self.latest, VERSION) else "", "page": PAGE, "by_itself": by_itself(),
                "state": self.state, "done": self.done, "error": self.error, "checked": self.checked}

    def _now(self, state, done=0, error=""):
        self.state, self.done, self.error = state, done, error
        self.tell()

    def watch(self):
        """Asks when Study opens and once a day, unless the settings say not to."""
        for folder in [f for name in (TEMPORARY, "yomibento-update-") for f in Path(tempfile.gettempdir()).glob(name + "*")]:
            try:
                if folder.stat().st_mtime < time.time() - 60 * 60:
                    shutil.rmtree(folder, ignore_errors=True)
            except OSError:
                pass
        self.stop.wait(3)
        while not self.stop.is_set():
            mode = config.load()["updates"]
            if mode != "off" and SOURCE != "off":
                self.check(quiet=True)
                if mode == "auto" and by_itself() and self.facts()["latest"] and self.state == "idle" and PACKAGE:
                    self.download(keep=True)
            self.stop.wait(EVERY)

    def check(self, quiet=False):
        with self.lock:
            if self.state not in ("idle", "failed"):
                return
            self._now("checking")
        try:
            request = urllib.request.Request(SOURCE, headers={"User-Agent": "ukiwa", "Accept": "application/vnd.github+json"})
            with urllib.request.urlopen(request, timeout=20, context=config.trust()) as answer:
                release = json.load(answer)
            self.latest = str(release["tag_name"]).removeprefix("v")
            self.asset = next((a for a in release["assets"] if a["name"] == PACKAGE), None)
            self.checked = int(time.time())
            self._now("idle")
        except (OSError, ValueError, KeyError, TypeError) as error:
            print("update:", repr(error), flush=True)
            # Asked by itself, without the Internet: nobody has to know.
            self._now("idle") if quiet else self._now("failed", error="Could not look for a new version. Check your connection.")

    def download(self, keep=False):
        """The package, checked against what GitHub says of it. True when it is here."""
        if self.file and self.file.is_file():
            return True
        self._now("downloading")
        folder = None
        try:
            url, size, sha = self.asset["browser_download_url"], int(self.asset["size"]), str(self.asset["digest"]).removeprefix("sha256:")
            folder = Path(tempfile.mkdtemp(prefix=TEMPORARY))
            digest, got, told = hashlib.sha256(), 0, 0
            with urllib.request.urlopen(url, timeout=60, context=config.trust()) as answer, open(folder / PACKAGE, "wb") as out:
                while block := answer.read(1 << 18):
                    if self.stop.is_set():
                        raise OSError("closing")
                    out.write(block)
                    digest.update(block)
                    got += len(block)
                    if got * 100 // max(size, 1) > told:
                        told = got * 100 // max(size, 1)
                        self.done = min(told, 100)
                        self.tell()
            if got != size or digest.hexdigest() != sha:
                raise OSError("the download is damaged")
            (folder / PACKAGE).chmod(0o755)
            self.file = folder / PACKAGE
            self._now("ready" if keep else "installing", 100)
            return True
        except (OSError, ValueError, KeyError, TypeError) as error:
            print("update:", repr(error), flush=True)
            if folder:
                shutil.rmtree(folder, ignore_errors=True)
            self._now("failed", error="The new version could not be downloaded. Check your connection.")
            return False

    def install(self):
        """Asked for on the page: installs now and comes back as the new version."""
        with self.lock:
            if self.state not in ("idle", "failed", "ready") or not self.facts()["latest"] or not by_itself():
                return
            self.state = "installing"
        threading.Thread(target=self._install, daemon=True).start()

    def _install(self):
        if PACKAGE and not self.download():
            return
        self._now("installing", 100)
        overlay = overlay_runs()
        if sys.platform == "win32":
            # A program that runs cannot be replaced there: the installer ends us and opens us again.
            _apart(self._command() + ["/REOPEN"] + ["/OVERLAY"] * overlay)
            return
        try:
            for command in self._command():
                ran = subprocess.run([str(c) for c in command], cwd=config.DATA, env=self._environment(), stdin=subprocess.DEVNULL,
                                     capture_output=True, text=True, errors="replace")
                if ran.returncode:
                    raise OSError(f"{ran.returncode}: {(ran.stdout + ran.stderr)[-2000:]}")
        except OSError as error:
            print("update:", error, flush=True)
            return self._now("failed", error="The new version could not be installed.")
        self._clean()
        if overlay:
            subprocess.run([str(config.OVERLAY), "quit"], check=False, timeout=30)
            time.sleep(1)
            _apart([config.OVERLAY, "background"], cwd=config.DATA)
        self.then = "again"
        self._now("restarting", 100)
        time.sleep(0.5)  # so that the page hears it
        self.quit()

    def _command(self):
        """The installer's command on Windows, and elsewhere the commands one after the other."""
        translation = (config.DATA / "models/sugoi").is_dir()
        if sys.platform == "win32":
            return [str(self.file), "/S"] + ["/NOTRANSLATION"] * (not translation)
        if sys.platform == "darwin":
            # Its folder there has the name it was installed by, which was ukiwa until 0.2.3.
            return [[BREW, "update"], [BREW, "upgrade", "--cask", HOME.as_posix().split("/Caskroom/")[1].split("/")[0]]]
        return [[self.file, "--install"] + ["--no-translation"] * (not translation)]

    @staticmethod
    def _environment():
        more = {"APPIMAGE_EXTRACT_AND_RUN": "1"} if sys.platform == "linux" else {"PATH": "/opt/homebrew/bin:" + os.environ.get("PATH", "/usr/bin:/bin")}
        return os.environ | more

    def _clean(self):
        if self.file:
            shutil.rmtree(self.file.parent, ignore_errors=True)
            self.file = None

    def closing(self):
        """Study is being closed: what "Automatic" downloaded goes in now, with nobody waiting for it."""
        self.stop.set()
        if self.then or self.state != "ready" or not self.file or config.load()["updates"] != "auto":
            if self.state == "ready":
                self._clean()
            return
        if sys.platform == "win32":
            _apart(self._command() + ["/OVERLAY"] * overlay_runs())
        else:  # an overlay that is running goes on as it is until it is started again
            _apart(self._command()[0], cwd=config.DATA, env=self._environment())

    def finish(self, page_stays):
        """After the server has ended. Becomes the new version when there is one to become."""
        if self.then != "again":
            return
        signal.signal(signal.SIGTERM, signal.SIG_DFL)
        python = config.DATA / "venv/bin/python"
        command = sys.argv[1:2] if sys.argv[1:2] == ["serve"] else ["reopen" if page_stays else "study"]
        os.chdir(config.DATA)
        os.execv(python, [str(python), "-m", "ukiwa", *command])
