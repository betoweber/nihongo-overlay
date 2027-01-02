"""Makes the package people download, for the system it runs on. Needs dist/ from overlay/build.sh.
--names-before copies the three that older versions download to the names they know.

Linux    dist/Ukiwa-x86_64.AppImage         (needs mksquashfs)
Windows  dist/Ukiwa-Setup-x86_64.exe        (needs NSIS)
macOS    dist/Ukiwa-macos-arm64-app.tar.gz  (Casks/ukiwa.rb downloads it)

Each one carries a Python of its own and the same install.py as the source, which then downloads the
models: they are large, and the translation model may not be passed on by others.
"""
import hashlib
import os
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
import models  # noqa: E402

DIST = ROOT / "dist"
VERSION = (HERE / "version.txt").read_text().strip()
PYTHON = "https://github.com/astral-sh/python-build-standalone/releases/download/20261215/cpython-3.13.18%2B20261215-"
SYSTEM = {
    "linux": ("x86_64-unknown-linux-gnu", "ff74eb4cbfedf13968cb04545b4626bbcd1c05bf976f7dbaa625cb5143ef44b7", "bin/python3",
              ["ukiwa", "libukiwa_ct2.so"], "Ukiwa-x86_64.AppImage"),
    "win32": ("x86_64-pc-windows-msvc", "8eeb270d51cc9cd544cb6c314719f170b251859b61016ec7915494d016ef5932", "python.exe",
              ["ukiwa.exe", "ukiwa_ct2.dll"], "Ukiwa-Setup-x86_64.exe"),
    "darwin": ("aarch64-apple-darwin", "d48c41b0e03bb060c3a87e18b00e4b1947671fb0286fa6c9066e1637f40c82c8", "bin/python3",
               ["Ukiwa.app"], "Ukiwa-macos-arm64-app.tar.gz"),
}
# What 0.2.3 and older look for when they update themselves. Each release has these too (release.yml).
NAMES_BEFORE = {"Ukiwa-x86_64.AppImage": "Yomibento-x86_64.AppImage", "Ukiwa-Setup-x86_64.exe": "Yomibento-Setup-x86_64.exe",
                "Ukiwa-online.tar.gz": "Yomibento-online.tar.gz"}
RUNTIME = ("https://github.com/AppImage/type2-runtime/releases/download/20251108/runtime-x86_64",
           "2fca8b443c92510f1483a883f60061ad09b46b978b2631c807cd873a47ec260d")
# What Python has and we do not use. Only the AppImage has a window of its own, made with Tk.
UNUSED = ["include", "libs", "Scripts", "share", "lib/pkgconfig", "bin/idle*", "bin/pydoc*", "bin/*config", "bin/pip*"]
UNUSED_LIB = ["idlelib", "ensurepip", "pydoc_data", "turtledemo", "test", "lib2to3", "site-packages/pip*", "config-*"]
# By system, because Windows would take lib/thread* for Lib/threading.py.
TK = {"win32": ["tcl", "DLLs/_tkinter*", "DLLs/tcl*", "DLLs/tk*"],
      "darwin": ["lib/tcl*", "lib/tk*", "lib/libtcl*", "lib/itcl*", "lib/thread*"]}


def drop(folder, patterns):
    for pattern in patterns:
        for path in folder.glob(pattern):
            shutil.rmtree(path) if path.is_dir() and not path.is_symlink() else path.unlink()


def python(target):
    name, sha, program, _, _ = SYSTEM[sys.platform]
    packed = DIST / "python.tar.gz"
    models.fetch(f"{PYTHON}{name}-install_only_stripped.tar.gz", packed, sha)
    with tarfile.open(packed) as tar:
        tar.extractall(target, filter="tar")
    folder = target / "python"
    library = folder / ("Lib" if sys.platform == "win32" else "lib/python3.13")
    subprocess.run([folder / program, "-m", "pip", "install", "-q", "--disable-pip-version-check", "--no-compile", "--target",
                    library / "site-packages", "-r", ROOT / "requirements.txt", "certifi==2026.11.20"], check=True)
    drop(folder, UNUSED)
    drop(library, UNUSED_LIB)
    if sys.platform != "linux":
        drop(folder, TK[sys.platform])
        drop(library, ["tkinter", "lib-dynload/_tkinter*"])
    for path in list(folder.rglob("__pycache__")):
        shutil.rmtree(path)


def fill(folder):
    python(folder)
    for name in ("install.py", "models.py", "requirements.txt", "LICENSE", "ADDITIONAL-TERMS.md", "TRADEMARKS.md", "overlay/native/icon.ico", "overlay/native/icon.icns",
                 "packaging/appimage.py", "packaging/homebrew.sh", "packaging/icon.png", "third_party/jisho/core/tools/pack_ipadic.py"):
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / name, folder / name)
    for name in ("ukiwa", "yomibento"):  # the second only starts the first (ukiwa/before.py)
        shutil.copytree(ROOT / name, folder / name, ignore=shutil.ignore_patterns("__pycache__"))
    notices = ("NOTICES.md", "shots/NOTICE.md", "shots/LICENSE", "jisho/LICENSE", "jisho/LICENSE-APACHE-2.0.txt")
    (folder / "NOTICES").write_text("\n".join((ROOT / "third_party" / name).read_text("utf-8") for name in notices), "utf-8")
    (folder / "dist").mkdir()
    for name in SYSTEM[sys.platform][3]:
        copy = shutil.copytree if (DIST / name).is_dir() else shutil.copy2
        copy(DIST / name, folder / "dist" / name)
    # Nothing we need was dropped.
    subprocess.run([folder / "python" / SYSTEM[sys.platform][2], "-B", "-c", "import install, fsrs, certifi, sqlite3, ssl, venv, ukiwa.server"
                    + (", tkinter" if sys.platform == "linux" else "")], cwd=folder, check=True)
    # Tells one build from another, so that opening a newer AppImage updates.
    mark = hashlib.sha256()
    for path in sorted(p for p in folder.rglob("*") if p.is_file() and "python" not in p.relative_to(folder).parts[:1]):
        mark.update(path.relative_to(folder).as_posix().encode() + path.read_bytes())
    (folder / "build.txt").write_text(f"{VERSION} {mark.hexdigest()[:12]}\n")


def appimage(folder, out):
    (folder / "AppRun").write_text('#!/bin/sh\nunset PYTHONHOME PYTHONPATH\nhere=$(dirname "$(readlink -f "$0")")\n'
                                   'exec "$here/ukiwa/python/bin/python3" -B "$here/ukiwa/packaging/appimage.py" "$@"\n')
    (folder / "AppRun").chmod(0o755)
    (folder / "ukiwa.desktop").write_text("[Desktop Entry]\nType=Application\nName=Ukiwa\nExec=ukiwa\nIcon=ukiwa\n"
                                              "Comment=Read the Japanese on your screen\nCategories=Education;\n")
    shutil.copyfile(HERE / "icon.png", folder / "ukiwa.png")
    (folder / ".DirIcon").symlink_to("ukiwa.png")
    runtime, squash = DIST / "runtime", DIST / "app.squashfs"
    models.fetch(RUNTIME[0], runtime, RUNTIME[1])
    squash.unlink(missing_ok=True)
    subprocess.run(["mksquashfs", folder, squash, "-root-owned", "-noappend", "-comp", "zstd", "-Xcompression-level", "19", "-quiet", "-no-progress"], check=True)
    out.write_bytes(runtime.read_bytes() + squash.read_bytes())
    out.chmod(0o755)
    squash.unlink()


def setup(folder, out):
    makensis = shutil.which("makensis") or Path(os.environ["PROGRAMFILES(X86)"]) / "NSIS/makensis.exe"
    subprocess.run([makensis, "-V2", "-INPUTCHARSET", "UTF8", f"-DBUNDLE={folder / 'ukiwa'}", f"-DVERSION={VERSION}", f"-DOUT={out}",
                    HERE / "windows.nsi"], check=True)


def archive(folder, out):
    (folder / "ukiwa").rename(folder / "yomibento")  # where the published cask looks for it
    subprocess.run(["tar", "-czf", out, "-C", folder, "yomibento"], check=True, env=os.environ | {"COPYFILE_DISABLE": "1"})


def main():
    folder = DIST / "package"
    shutil.rmtree(folder, ignore_errors=True)
    (folder / "ukiwa").mkdir(parents=True)
    fill(folder / "ukiwa")
    out = DIST / SYSTEM[sys.platform][4]
    {"linux": appimage, "win32": setup, "darwin": archive}[sys.platform](folder, out)
    shutil.rmtree(folder)
    out.with_name(out.name + ".sha256").write_text(f"{models.digest(out)}  {out.name}\n", newline="\n")
    print(f"{out} {out.stat().st_size / 1e6:.0f} MB")


if __name__ == "__main__":
    if sys.argv[1:] == ["--names-before"]:
        for new, old in NAMES_BEFORE.items():
            shutil.copyfile(DIST / new, DIST / old)
    else:
        main()
