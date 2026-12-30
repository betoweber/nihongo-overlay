"""Installs the package of this system from dist/ the way people do, and opens the Study it installed.

python tests/package.py [--remove]   --remove also takes it away afterwards and looks at what stays
"""
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from yomibento import config  # noqa: E402

DIST = ROOT / "dist"
VENV = config.DATA / "venv"


def sh(*command, **more):
    print("+", *command, flush=True)
    return subprocess.run([str(c) for c in command], check=True, timeout=600, **more)


def cask():
    """Homebrew takes casks only from a tap, so this one gets the file we just built."""
    tap = Path(subprocess.run(["brew", "--repository"], check=True, capture_output=True, text=True).stdout.strip()) / "Library/Taps/betoweber/homebrew-yomibento"
    (tap / "Casks").mkdir(parents=True, exist_ok=True)
    packed = DIST / "Yomibento-macos-arm64-app.tar.gz"
    text = (ROOT / "Casks/yomibento.rb").read_text()
    lines = [f'  url "file://{packed}"' if line.startswith("  url ") else
             f'  sha256 "{(DIST / (packed.name + ".sha256")).read_text().split()[0]}"' if line.startswith("  sha256 ") else line
             for line in text.splitlines()]
    (tap / "Casks/yomibento.rb").write_text("\n".join(lines) + "\n")
    sh("git", "init", "-q", tap)


def install():
    """Returns the folder the package lives in."""
    if sys.platform == "win32":
        folder = Path(os.environ["LOCALAPPDATA"]) / "Programs/Yomibento"
        try:
            sh(DIST / "Yomibento-Setup-x86_64.exe", "/S")
        except subprocess.CalledProcessError:
            sh(folder / "python/python.exe", folder / "install.py")  # the installer has no console: say here what is wrong
            raise
        return folder
    if sys.platform == "darwin":
        cask()
        room = Path("/opt/homebrew/Caskroom/yomibento")
        # The second time it is taken away and installed again, as in an update.
        said = sh("brew", "reinstall" if room.exists() else "install", "--cask", "betoweber/yomibento/yomibento", stderr=subprocess.PIPE, text=True).stderr
        print(said)
        assert "deprecated" not in said, "Homebrew will stop accepting something in the cask"
        return next(room.glob("*/yomibento"))
    sh(DIST / "Yomibento-x86_64.AppImage", "--install", env=os.environ | {"APPIMAGE_EXTRACT_AND_RUN": "1"})
    return config.DATA / "app"


def remove(folder):
    if sys.platform == "win32":
        sh(folder / "uninstall.exe", "/S")
        for _ in range(60):  # it goes on by itself, from a copy
            if not folder.exists():
                break
            time.sleep(1)
    elif sys.platform == "darwin":
        sh("brew", "uninstall", "--cask", "yomibento")
    else:
        sh(DIST / "Yomibento-x86_64.AppImage", "--remove", env=os.environ | {"APPIMAGE_EXTRACT_AND_RUN": "1"})


def main():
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
                    assert b"Yomibento" in page.read()
                break
            except OSError:
                if not left:
                    raise
                time.sleep(0.5)
    finally:
        study.kill()
        study.wait()
    print("ok     Study opens with the package's own Python")
    if "--remove" in sys.argv:
        remove(folder)
        assert not folder.exists() and not config.OVERLAY.exists() and not VENV.exists()
        assert config.STUDY.exists(), "the study data is gone"
        print("ok     removed, and the study data stays")


if __name__ == "__main__":
    main()
