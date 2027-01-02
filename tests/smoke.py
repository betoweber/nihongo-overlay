"""The whole trip on a real desktop, with the installed overlay: a line in a full-screen window, the
shortcut, the strip, the pause, the line in Study's inbox. The GitHub workflow runs it on every system.

python tests/smoke.py [FOLDER FOR PICTURES]   Needs Pillow for the pictures and Tk for the window.
"""
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent.parent))
from yomibento import config  # noqa: E402

LINE = "この先は危ないから、気をつけて。"
NEXT = "あの山の上に、古いお城があります。"
SHORTCUT = {"win32": (0x10, 0x77), "linux": "shift+F8"}.get(sys.platform)


def game(heart):
    """A window over the whole screen that says it is alive."""
    import tkinter
    root = tkinter.Tk()
    root.title("Game")
    root.configure(bg="#201018")
    root.attributes("-fullscreen", True)
    family = {"win32": "Yu Gothic", "darwin": "Hiragino Sans"}.get(sys.platform, "Noto Sans CJK JP")
    said = tkinter.Label(root, text=LINE, font=(family, 30), bg="#201018", fg="white")
    said.pack(pady=120)

    def beat(n=0):
        if heart.with_name("next").exists():
            said["text"] = NEXT
        heart.write_text(str(n))
        root.after(100, beat, n + 1)
    root.lift()
    root.focus_force()
    beat()
    root.mainloop()


def press():
    if command := os.environ.get("YOMIBENTO_PRESS"):  # for Wayland, where every desktop has its own way
        subprocess.run(command.split(), check=True, timeout=20, stdout=subprocess.DEVNULL)
    elif sys.platform == "win32":
        import ctypes
        for k in SHORTCUT:
            ctypes.windll.user32.keybd_event(k, 0, 0, 0)
        for k in reversed(SHORTCUT):
            ctypes.windll.user32.keybd_event(k, 0, 2, 0)
    elif sys.platform == "darwin":
        subprocess.run(["osascript", "-e", 'tell application "System Events" to key code 100 using {shift down}'], check=True, timeout=30)
    else:
        subprocess.run(["xdotool", "key", SHORTCUT], check=True)


def until(what, seconds, check):
    end = time.time() + seconds
    while time.time() < end:
        if found := check():
            return found
        time.sleep(0.1)
    raise SystemExit("FAILED: " + what)


def memory(pid):
    """In MB, as the system's own tool tells it."""
    if sys.platform == "win32":
        row = subprocess.run(["tasklist", "/fi", f"pid eq {pid}", "/fo", "csv", "/nh"], capture_output=True, text=True).stdout
        return int("".join(c for c in row.split('","')[-1] if c.isdigit())) // 1024
    return int(subprocess.run(["ps", "-o", "rss=", "-p", str(pid)], capture_output=True, text=True).stdout) // 1024


def main():
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "smoke")
    out.mkdir(exist_ok=True)
    heart = Path(tempfile.mkdtemp()) / "heart"
    program = config.overlay_program() or sys.exit("The overlay is not installed.")

    def alive():
        before = heart.read_text() if heart.exists() else ""
        time.sleep(0.6)
        return heart.exists() and heart.read_text() != before

    def picture(name):
        try:
            from PIL import Image, ImageGrab
            if command := os.environ.get("YOMIBENTO_PICTURE"):  # for Wayland: a command that writes the file it is given
                subprocess.run([*command.split(), out / f"{name}.png"], check=True, timeout=20, stdout=subprocess.DEVNULL)
                image = Image.open(out / f"{name}.png")
            else:
                image = ImageGrab.grab()
                image.save(out / f"{name}.png")
            return image.convert("RGB")
        except Exception as error:  # noqa: BLE001  (a picture helps to look; the checks below decide)
            print("no picture:", error)

    def strip():
        """How much of the lower middle has the strip's dark blue and not the window's red."""
        image = picture("now")
        if not image:
            return 1
        w, h = image.size
        points = [image.getpixel((w * x // 100, h * y // 100)) for x in range(35, 66) for y in range(10, 98)]
        return sum(b > r for r, _, b in points) / len(points)

    def lines():
        if not config.INBOX.exists():
            return []
        return [json.loads(line) for line in config.INBOX.read_text("utf-8").splitlines()]

    programs = config.DATA / "programs.json"
    programs.unlink(missing_ok=True)
    config.INBOX.unlink(missing_ok=True)
    (config.DATA / "overlay.json").write_text('{"freeze":true,"introduced":true}', "utf-8")
    window = subprocess.Popen([sys.executable, str(HERE), "game", str(heart)])
    overlay = None
    failed = []

    def check(what, good):
        print("ok    " if good else "FAILED", what, flush=True)
        if not good:
            failed.append(what)
    try:
        until("the window opens", 20, alive)
        overlay = subprocess.Popen([program], env=os.environ | {"YOMIBENTO_FOREGROUND": "1"})
        time.sleep(2.5)
        picture("1-start")
        check("it runs", overlay.poll() is None)
        time.sleep(4.5)  # the greeting goes
        print("       waiting:", memory(overlay.pid), "MB")
        if sys.platform == "win32":  # what shell_win.c sees of a game that hides the mouse: this one does not
            import ctypes
            seen = (ctypes.c_uint64 * 3)(24)
            ctypes.windll.user32.GetCursorInfo(seen)
            print("       the mouse: flags", seen[0] >> 32, "cursor", seen[1])
        start = time.time()
        press()
        try:
            until("", 25, lambda: strip() > 0.08)
            check("the shortcut", True)
        except SystemExit:
            picture("2-shortcut")
            check("the shortcut", False)
            start = time.time()
            subprocess.run([program, "read"], timeout=20)
            until("no line was read", 25, lambda: strip() > 0.08)
        print(f"       {time.time() - start:.1f} s to the words, with the models loading")
        time.sleep(15)  # the translation, whose model loads last
        full = strip()
        (out / "now.png").replace(out / "2-line.png")
        check(f"the strip is on screen ({full:.0%})", full > 0.08)
        check("a game nobody said yes to goes on", alive())
        # The same text is still there, so the shortcut closes the strip, and without stopping the game again.
        subprocess.run([program, "toggle"], timeout=20)
        time.sleep(0.6)
        check("the strip goes", strip() < 0.02)
        check("the game goes on", alive())
        time.sleep(6)
        check("and stays away", strip() < 0.02)
        (out / "now.png").unlink(missing_ok=True)
        # Study gets the line when the strip closes.
        line = until("no line was kept", 5, lines)[-1]
        print("      ", line["text"], "|", line["translation"])
        check("the text", line["text"] == LINE)
        check("the translation", "careful" in line["translation"].lower())
        # No answer was a no. From here on it is a yes, as the menu would make it.
        told = json.loads(programs.read_text("utf-8")) if programs.exists() else {"programs": []}
        check(f"the game is known by its file {told}", len(told["programs"]) == 1 and not told["programs"][0]["pause"] and "smoke.py" in told["programs"][0]["id"])
        programs.write_text(json.dumps({"programs": [p | {"pause": True} for p in told["programs"]]}), "utf-8")
        # With another text on the screen, the open strip reads that one.
        subprocess.run([program, "read"], timeout=20)
        until("no line was read", 25, lambda: strip() > 0.08)
        time.sleep(6)
        heart.with_name("next").touch()
        check("paused", not alive())
        subprocess.run([program, "toggle"], timeout=20)
        time.sleep(12)
        check("the strip is there for the new text", strip() > 0.08)
        (out / "now.png").replace(out / "3-next.png")
        subprocess.run([program, "toggle"], timeout=20)
        until("the new text was not kept", 20, lambda: lines()[-1]["text"] == NEXT)
        subprocess.run([program, "settings"], timeout=20)
        time.sleep(0.8)
        picture("4-settings")
        subprocess.run([program, "read"], timeout=20)
        time.sleep(2)
        check("paused again", not alive())
        overlay.kill()
        overlay.wait()
        time.sleep(1.5)
        check("the game wakes when the overlay is killed", alive())
        left = [p.name for p in Path(tempfile.gettempdir()).glob("yomibento-*.rgba")]
        check(f"no picture of the screen stays {left}", not left)
        overlay = subprocess.Popen([program], env=os.environ | {"YOMIBENTO_FOREGROUND": "1"})
        time.sleep(1.5)
        subprocess.run([program, "quit"], timeout=20)
        check("quit ends it", until("quit", 10, lambda: overlay.poll() is not None))
    finally:
        for p in (window, overlay):
            if p and p.poll() is None:
                p.kill()
        config.INBOX.unlink(missing_ok=True)
        programs.unlink(missing_ok=True)
    sys.exit("\n".join(["", "FAILED:"] + failed) if failed else 0)


if __name__ == "__main__":
    game(Path(sys.argv[2])) if sys.argv[1:2] == ["game"] else main()
