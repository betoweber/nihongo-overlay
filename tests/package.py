"""Installs the package of this system from dist/ the way people do, and opens the Study it installed.

python tests/package.py [--remove]   --remove also takes it away afterwards and looks at what stays
python tests/package.py --from 0.3.0 installs that one from the releases page and updates it to this one from its own page,
                                     as people who have it do (not on macOS, where Homebrew does it)
"""
import hashlib
import http.server
import json
import os
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "packaging")]
import bundle  # noqa: E402
import models  # noqa: E402
from yomibento import config, startup  # noqa: E402

DIST = ROOT / "dist"
VENV = config.DATA / "venv"


def sh(*command, **more):
    print("+", *command, flush=True)
    return subprocess.run([str(c) for c in command], check=True, timeout=600, **more)


def cask():
    """Homebrew takes casks only from a tap, so this one gets the file we just built."""
    tap = Path(subprocess.run(["brew", "--repository"], check=True, capture_output=True, text=True).stdout.strip()) / "Library/Taps/betoweber/homebrew-ukiwa"
    (tap / "Casks").mkdir(parents=True, exist_ok=True)
    packed = DIST / "Ukiwa-macos-arm64-app.tar.gz"
    text = (ROOT / "Casks/ukiwa.rb").read_text()
    lines = [f'  url "file://{packed}"' if line.startswith("  url ") else
             f'  sha256 "{(DIST / (packed.name + ".sha256")).read_text().split()[0]}"' if line.startswith("  sha256 ") else line
             for line in text.splitlines()]
    (tap / "Casks/ukiwa.rb").write_text("\n".join(lines) + "\n")
    sh("git", "init", "-q", tap)


def one_line(*options):
    """The line for a terminal on Linux, with the script of the download page and the file we just built."""
    with (ROOT / "site/install.sh").open("rb") as script:
        sh("sh", "-s", "--", *options, stdin=script, env=os.environ | {"UKIWA_FROM": DIST.as_uri()})


def install(installer=None):
    """Returns the folder the package lives in."""
    if sys.platform == "linux" and not installer:
        one_line()
        return config.DATA / "app"
    installer = installer or DIST / bundle.SYSTEM[sys.platform][4]
    if sys.platform == "win32":
        folder = Path(os.environ["LOCALAPPDATA"]) / "Programs/Yomibento"
        try:
            sh(installer, "/S")
        except subprocess.CalledProcessError:
            sh(folder / "python/python.exe", folder / "install.py")  # the installer has no console: say here what is wrong
            raise
        return folder
    if sys.platform == "darwin":
        cask()
        room = Path("/opt/homebrew/Caskroom/ukiwa")
        # The second time it is taken away and installed again, as in an update.
        said = sh("brew", "reinstall" if room.exists() else "install", "--cask", "betoweber/ukiwa/ukiwa", stderr=subprocess.PIPE, text=True).stderr
        print(said)
        assert "deprecated" not in said, "Homebrew will stop accepting something in the cask"
        return next(room.glob("*/yomibento"))
    sh(installer, "--install", env=os.environ | {"APPIMAGE_EXTRACT_AND_RUN": "1"})
    return config.DATA / "app"


def remove(folder):
    if sys.platform == "win32":
        sh(folder / "uninstall.exe", "/S")
        for _ in range(60):  # it goes on by itself, from a copy
            if not folder.exists():
                break
            time.sleep(1)
    elif sys.platform == "darwin":
        sh("brew", "uninstall", "--cask", "ukiwa")
    else:
        one_line("--remove")


def update(python, before=None, after=None):
    """Study installs a newer version from its own page: here the same package, called 99.0.0. `before` and `after` are
    called while it answers."""
    packed = DIST / bundle.SYSTEM[sys.platform][4]

    class Releases(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            body = packed.read_bytes() if self.path == "/file" else json.dumps({"tag_name": "v99.0.0", "assets": [{
                "name": name, "size": packed.stat().st_size, "digest": "sha256:" + hashlib.sha256(packed.read_bytes()).hexdigest(),
                "browser_download_url": f"http://127.0.0.1:{self.server.server_port}/file"} for name in names]}).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    def ask(what=None):
        return api("update", what and {"do": what})

    names = [packed.name, bundle.NAMES_BEFORE[packed.name]]
    releases = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Releases)
    threading.Thread(target=releases.serve_forever, daemon=True).start()
    study = subprocess.Popen([python, "-m", "yomibento", "serve"], cwd=config.DATA,
                             env=os.environ | {"YOMIBENTO_UPDATES": f"http://127.0.0.1:{releases.server_port}/latest"})
    began, seen = 0, ""
    for _ in range(1200):
        try:
            facts = ask()
            if not began and facts["latest"]:
                assert facts["by_itself"], facts
                if before:
                    before()
                began = time.monotonic()
                facts = ask("install")
            assert facts["state"] != "failed", facts
            if seen in ("installing", "restarting") and facts["state"] == "idle":
                if after:
                    after()
                break
            seen = facts["state"]
        except OSError:
            seen = seen and "restarting"
        time.sleep(0.25)
    else:
        if sys.platform == "win32":  # what it is waiting for
            subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'yomibento|update' } | "
                            "ForEach-Object { \"$($_.ProcessId) < $($_.ParentProcessId) $($_.CreationDate) $($_.CommandLine)\" }"], check=False, timeout=60)
        raise AssertionError(f"the update did not end: {seen}")
    print(f"ok     updated from its own page in {time.monotonic() - began:.0f} s")
    if sys.platform == "win32":  # opened again by the installer, so not our child
        subprocess.run(["taskkill", "/F", "/IM", "pythonw.exe"], check=False)
    study.kill()
    study.wait()
    releases.shutdown()


def api(path, body=None, method=None):
    request = urllib.request.Request(f"http://127.0.0.1:{config.PORT}/api/{path}", body and json.dumps(body).encode(), {"X-Yomibento": "1"}, method=method)
    with urllib.request.urlopen(request, timeout=30) as answer:
        return json.load(answer)


def menu():
    """The names people see of what is installed."""
    if sys.platform == "win32":
        return {p.stem for p in (Path(os.environ["APPDATA"]) / "Microsoft/Windows/Start Menu/Programs").glob("*.lnk")}
    places = [Path.home() / ".local/share/applications", Path.home() / ".config/autostart"]
    return {line[5:] for place in places for p in place.glob("yomibento*.desktop") for line in p.read_text("utf-8").split("\n") if line.startswith("Name=")}


def since(version):
    """Somebody who has used an older version lets it update itself: nothing of theirs is lost."""
    name, study = bundle.SYSTEM[sys.platform][4], "Ukiwa Study"
    if version < "0.3.0":  # it had another name
        name, study = bundle.NAMES_BEFORE[name], "Yomibento Study"
    installer = DIST / "before" / name
    models.fetch(f"https://github.com/betoweber/yomibento/releases/download/v{version}/{name}", installer)
    installer.chmod(0o755)
    install(installer)
    had = {}

    def use():
        assert api("update")["version"] == version
        found = api("search?q=%E5%8B%87%E8%80%85")[0]["id"]
        api("words", {"entry": found, "sentence": "勇者よ、この村を救ってくれないか。"})
        api("words", {"word": "浮き輪の村", "meaning": "a word of my own"})
        api("settings", {"theme": "tako", "level": "intermediate"}, "PATCH")
        assert api("computer", {"study": True, "overlay": True}, "PATCH")["done"]
        had.update({path: api(path) for path in ("words", "settings", "computer")})
        assert had["words"]["total"] == 2 and study in menu(), menu()

    def look():
        assert api("update")["version"] == bundle.VERSION
        for path in ("words", "settings"):
            now = api(path)
            assert {k: now[k] for k in had[path]} == had[path], (path, had[path], now)
        # Until 0.3.1 the overlay's start and shortcut stood beside Study's, and now with the rest of the overlay.
        now, was = api("computer"), had["computer"]
        assert (now["study"], now["overlay"]["startup"], now["overlay"]["key"]) == (was["study"], was["overlay"], was["key"]), (was, now)
        assert {"Ukiwa", "Ukiwa Study"} <= menu() and not any("Yomibento" in name for name in menu()), menu()
        # As it was found, for the steps after this one.
        for name in ("study", "startup"):
            api("computer", {name: False}, "PATCH")
        api("settings", {"theme": "grape", "level": ""}, "PATCH")

    update(VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python"), use, look)
    print(f"ok     {version} became {bundle.VERSION}; the words, the settings and what starts with the computer are the same")


def main():
    if sys.argv[1:2] == ["--from"]:
        return since(sys.argv[2])
    folder = install()
    python = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    where = subprocess.run([python, "-c", "import sys, fsrs, yomibento; print(sys.base_prefix); print(yomibento.__file__)"], cwd=config.DATA,
                           check=True, capture_output=True, text=True).stdout.split("\n")
    for path in where[:2]:
        assert folder.resolve() in Path(path).resolve().parents, f"{path} is not in {folder}"
    assert config.OVERLAY.is_file() and config.DICTIONARY.is_file()
    study = subprocess.Popen([python, "-m", "yomibento", "serve"], cwd=config.DATA)
    try:
        for left in range(40, -1, -1):
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{config.PORT}/", timeout=5) as page:
                    assert b"Ukiwa" in page.read()
                break
            except OSError:
                if not left:
                    raise
                time.sleep(0.5)
    finally:
        study.kill()
        study.wait()
    print("ok     Study opens with the package's own Python")
    if sys.platform != "darwin":  # there Homebrew does it, from what is published
        update(python)
    if "--remove" in sys.argv:
        remove(folder)
        assert not folder.exists() and not config.OVERLAY.exists() and not VENV.exists()
        assert config.STUDY.exists(), "the study data is gone"
        print("ok     removed, and the study data stays")


if __name__ == "__main__":
    main()
