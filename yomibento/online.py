"""The online copy keeps up with the app, so that both are always the same version.

The app says at every exchange which version it is (sync.py). A copy that is older downloads that version of itself from
GitHub's releases, a package made for this (release.yml), and goes on as it. Only a published version is taken, checked against
the checksum GitHub gives, and never an older one: who has the password can ask for nothing else.

The package has Study alone. The dictionary, the voice and Python stay those of the server's image, so the new version is first
asked whether they are enough for it (`python -m yomibento check`). When they are not, the image has to be built again.

In YOMIBENTO_PROGRAM:  <version>/   what was downloaded; the newest one runs, unless the image is newer
                       starting     "<version> <times>" while it has not answered yet: after three times the image runs instead
                       failed       the version that did not work here
"""
import hashlib
import io
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

from . import config, speech, update

# Set in deploy/Dockerfile. Without it the online copy only changes when somebody replaces it.
PROGRAM = Path(os.environ["YOMIBENTO_PROGRAM"]) if os.environ.get("YOMIBENTO_PROGRAM") else None
PACKAGE = "Yomibento-online.tar.gz"
LARGEST = 60_000_000
AGAIN = 15 * 60  # seconds until a download that went wrong is tried again


def _read(name):
    try:
        return (PROGRAM / name).read_text("utf-8").split()
    except OSError:
        return []


def _installed():
    """The newest version downloaded that is newer than this one, or nothing."""
    found = ""
    for folder in PROGRAM.iterdir() if PROGRAM and PROGRAM.is_dir() else ():
        if re.fullmatch(r"\d+\.\d+\.\d+", folder.name) and update.newer(folder.name, found or update.VERSION):
            found = folder.name
    return found


def enter():
    """Becomes the version that was downloaded, when there is one. Only returns when this one is to run."""
    version = _installed()
    if not version:
        return
    before = _read("starting")
    times = int(before[1]) if before[:1] == [version] else 0
    if times >= 3:
        print(f"update: {version} does not start here", flush=True)
        config.write(PROGRAM / "failed", version)
        shutil.rmtree(PROGRAM / version, ignore_errors=True)
        return
    config.write(PROGRAM / "starting", f"{version} {times + 1}")
    signal.signal(signal.SIGTERM, signal.SIG_DFL)
    os.chdir(PROGRAM / version)
    os.execv(sys.executable, [sys.executable, "-m", "yomibento", "host"])


def check(voice):
    """Whether what is here is enough for this version: run by the version before it."""
    from . import dictionary, server  # noqa: F401  everything it needs to start
    if not dictionary.is_current():
        raise SystemExit("the dictionary is of another form")
    if voice and not speech.has_model():
        raise SystemExit("the voice is missing")


class Follower:
    def __init__(self):
        self.lock, self.busy, self.tried = threading.Lock(), False, 0
        self.quit = lambda: None  # ends the server
        self.ready = False  # a new version waits for the server to end

    def follow(self, version):
        """What becomes of the version the app has: "" (nothing to do), "updating" or "rebuild"."""
        if not isinstance(version, str) or not re.fullmatch(r"\d{1,4}\.\d{1,4}\.\d{1,4}", version) or not update.newer(version, update.VERSION):
            return ""
        if not PROGRAM or _read("failed") == [version]:
            return "rebuild"
        with self.lock:
            if self.busy or self.ready:
                return "updating"
            if self.tried and time.monotonic() - self.tried < AGAIN:
                return ""
            self.busy, self.tried = True, time.monotonic()
        threading.Thread(target=self._take, args=(version,), daemon=True).start()
        return "updating"

    def _take(self, version):
        folder = None
        try:
            package = self._download(version)
            PROGRAM.mkdir(parents=True, exist_ok=True)
            folder = Path(tempfile.mkdtemp(prefix="new-", dir=PROGRAM))
            with tarfile.open(fileobj=io.BytesIO(package), mode="r:gz") as archive:
                archive.extractall(folder, filter="data")
            if (folder / "packaging/version.txt").read_text("utf-8").split() != [version]:
                raise ValueError("another version is in the package")
            ran = subprocess.run([sys.executable, "-m", "yomibento", "check"] + ["voice"] * speech.has_model(), cwd=folder,
                                 stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace", timeout=120)
            if ran.returncode:
                print("update:", (ran.stdout + ran.stderr)[-2000:], flush=True)
                config.write(PROGRAM / "failed", version)
                return
            shutil.rmtree(PROGRAM / version, ignore_errors=True)
            folder.rename(PROGRAM / version)
            self.ready = True
        except (OSError, ValueError, KeyError, TypeError, StopIteration, tarfile.TarError, subprocess.SubprocessError) as error:
            print("update:", repr(error), flush=True)
        finally:
            if folder:
                shutil.rmtree(folder, ignore_errors=True)
            self.busy = False
        if self.ready:
            time.sleep(1)  # so that the answers on their way arrive
            self.quit()

    @staticmethod
    def _download(version):
        def get(url, most):
            request = urllib.request.Request(url, headers={"User-Agent": "yomibento"})
            with urllib.request.urlopen(request, timeout=60, context=config.trust()) as answer:
                return answer.read(most + 1)
        release = json.loads(get(update.SOURCE.replace("/latest", "/tags/v" + version), 5_000_000))
        if release["tag_name"] != "v" + version:
            raise ValueError("another version was offered")
        asset = next(a for a in release["assets"] if a["name"] == PACKAGE)
        package = get(asset["browser_download_url"], LARGEST)
        if len(package) > LARGEST or "sha256:" + hashlib.sha256(package).hexdigest() != asset["digest"]:
            raise ValueError("the download is damaged")
        return package

    def came_up(self):
        """Runs beside the server. Once it answers, what came before is not needed any more."""
        if not PROGRAM or not PROGRAM.is_dir():
            return
        for _ in range(60):
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{config.PORT}/", timeout=5).close()
                break
            except OSError:
                time.sleep(0.5)
        else:
            return
        (PROGRAM / "starting").unlink(missing_ok=True)
        with self.lock:
            for folder in PROGRAM.iterdir() if not self.busy else ():
                if folder.is_dir() and folder.resolve() != update.HOME:
                    shutil.rmtree(folder, ignore_errors=True)
