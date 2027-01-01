"""What the AppImage opens: it puts Yomibento in your data folder and in the menu, and later opens or removes it.

Yomibento-x86_64.AppImage                                a window
Yomibento-x86_64.AppImage --install [--no-translation]   without a window
Yomibento-x86_64.AppImage --remove                       takes it away; your study data stays

It does not run from inside the AppImage: the desktop gives pictures of the screen only to a program whose
place it knows, and an AppImage has a new place each time.
"""
import os
import shutil
import subprocess
import sys
import threading
from pathlib import Path

BUNDLE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BUNDLE))
from yomibento import config  # noqa: E402

APP = config.DATA / "app"
PYTHON = APP / "python/bin/python3"
STUDY = config.DATA / "venv/bin/python"
# Ours must not follow into the programs we open.
ENVIRONMENT = {k: v for k, v in os.environ.items() if k not in ("APPDIR", "APPIMAGE", "ARGV0", "OWD")}

PORTUGUESE = {
    "Read and learn the Japanese in your games": "Leia e aprenda o japonês dos seus jogos",
    "Install": "Instalar", "Update": "Atualizar", "Try again": "Tentar de novo", "Remove": "Remover", "Keep": "Manter", "Close": "Fechar",
    "Open the overlay": "Abrir o overlay", "Open Study": "Abrir o Study",
    "Automatic translation": "Tradução automática",
    "Downloads about 1 GB, keeps 270 MB.\nFor research only, not commercial use.": "Baixa cerca de 1 GB e guarda 270 MB.\nSó para pesquisa, sem uso comercial.",
    "Preparing…": "Preparando…", "Downloading…": "Baixando…", "Almost there…": "Quase pronto…", "Removing…": "Removendo…",
    "Ready. It is also in your application menu.": "Pronto. Ele também está no menu de aplicativos.",
    "Removed. Your words are still saved.": "Removido. As suas palavras continuam salvas.",
    "Remove Yomibento?\nYour words stay saved.": "Remover o Yomibento?\nAs suas palavras continuam salvas.",
    "Something could not be installed.\nCheck your connection and try again.": "Alguma parte não pôde ser instalada.\nConfira a sua conexão e tente de novo.",
}


def build(folder):
    try:
        return (folder / "build.txt").read_text()
    except OSError:
        return ""


def place():
    """Copies the package out of the AppImage, in one step."""
    part, old = APP.with_name("app.part"), APP.with_name("app.old")
    for folder in (part, old):
        shutil.rmtree(folder, ignore_errors=True)
    APP.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(BUNDLE, part, symlinks=True)
    if APP.exists():
        APP.rename(old)
    part.rename(APP)
    shutil.rmtree(old, ignore_errors=True)


def run(*arguments):
    """install.py, a line at a time. Ends with its exit code."""
    process = subprocess.Popen([PYTHON, "-u", APP / "install.py", *arguments], cwd=config.DATA, env=ENVIRONMENT, text=True,
                               encoding="utf-8", errors="replace", stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    for line in process.stdout:
        yield line.rstrip()
    yield process.wait()


def opened(*command):
    subprocess.Popen(command, cwd=config.DATA, env=ENVIRONMENT, start_new_session=True,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def without_window(arguments):
    if "--install" in arguments:
        place()
    elif not APP.exists():
        sys.exit("Yomibento is not installed.")
    code = 1
    for line in run(*(a for a in arguments if a != "--install")):
        if isinstance(line, int):
            code = line
        else:
            print(line, flush=True)
    sys.exit(code)


class Window:
    BACK, FACE, LINE, INK, SOFT, ACCENT, ON_ACCENT = "#121027", "#1f1b3e", "#564e9a", "#fbf8ff", "#bab3e0", "#cbadff", "#1c1838"
    WIDE, HIGH = 460, 500

    def __init__(self):
        import tkinter
        from tkinter import font
        self.tk = tkinter
        self.root = root = tkinter.Tk(className="Yomibento")
        root.title("Yomibento")
        self.k = k = max(1.0, root.winfo_fpixels("1i") / 96)
        self.pt = any(os.environ.get(name, "").startswith("pt") for name in ("LC_ALL", "LC_MESSAGES", "LANG", "LANGUAGE"))
        self.canvas = tkinter.Canvas(root, width=self.WIDE * k, height=self.HIGH * k, bg=self.BACK, highlightthickness=0)
        self.canvas.pack()
        root.resizable(False, False)
        self.picture = tkinter.PhotoImage(file=str(BUNDLE / "packaging/icon.png"))
        root.iconphoto(True, self.picture)
        self.small = self.picture.subsample(2) if k < 1.5 else self.picture
        family = next((f for f in ("Noto Sans", "Cantarell", "Ubuntu", "DejaVu Sans") if f in font.families()), "sans-serif")
        self.fonts = {size: font.Font(family=family, size=-round(size * k), weight=weight)
                      for size, weight in ((28, "bold"), (16, "bold"), (15, "normal"), (13, "normal"))}
        self.translate, self.done, self.buttons, self.shapes = True, 0.0, [], []
        root.bind("<Return>", lambda _: self.buttons and self.buttons[0]())
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.busy = False
        self.show_first()

    def close(self):
        if not self.busy:
            self.root.destroy()

    def say(self, text):
        return PORTUGUESE[text] if self.pt else text

    def text(self, y, text, size=15, fill=None, x=None, anchor="center"):
        self.canvas.create_text((x or self.WIDE / 2) * self.k, y * self.k, text=text, font=self.fonts[size], fill=fill or self.INK,
                                justify="left" if anchor == "w" else "center", anchor=anchor, width=(self.WIDE - 60) * self.k)

    def round(self, x0, y0, x1, y1, r, fill, line=None, tag=""):
        """Drawn as SVG: a canvas's own shapes have rough edges."""
        k, edge = self.k, 2 if line else 0
        wide, high = x1 - x0, y1 - y0
        image = self.tk.PhotoImage(format="svg", data=(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{wide * k:.0f}" height="{high * k:.0f}" viewBox="0 0 {wide} {high}">'
            f'<rect x="{edge / 2}" y="{edge / 2}" width="{wide - edge}" height="{high - edge}" rx="{r}" fill="{fill}" '
            f'stroke="{line or fill}" stroke-width="{edge}"/></svg>'))
        self.shapes.append(image)  # Tk forgets a picture nobody holds
        self.canvas.create_image(x0 * k, y0 * k, image=image, anchor="nw", tags=tag)

    def button(self, x0, x1, y, text, act, strong=False):
        tag = f"b{len(self.buttons)}"
        self.round(x0, y, x1, y + 48, 23, self.ACCENT if strong else self.FACE, self.ACCENT if strong else self.LINE, tag)
        self.canvas.create_text((x0 + x1) / 2 * self.k, (y + 24) * self.k, text=self.say(text), font=self.fonts[16],
                                fill=self.ON_ACCENT if strong else self.INK, tags=tag)
        self.canvas.tag_bind(tag, "<Button-1>", lambda _: act())
        self.canvas.tag_bind(tag, "<Enter>", lambda _: self.canvas.config(cursor="hand2"))
        self.canvas.tag_bind(tag, "<Leave>", lambda _: self.canvas.config(cursor=""))
        self.buttons.append(act)

    def page(self):
        self.canvas.delete("all")
        self.canvas.config(cursor="")
        self.buttons, self.shapes = [], []
        self.canvas.create_image(self.WIDE / 2 * self.k, 104 * self.k, image=self.small)
        self.text(196, "Yomibento", 28)

    def show_first(self):
        if build(APP) == build(BUNDLE) and STUDY.exists() and config.OVERLAY.exists():
            return self.show_ready("Read and learn the Japanese in your games")
        self.page()
        self.text(232, self.say("Read and learn the Japanese in your games"), 15, self.SOFT)
        self.round(40, 268, 420, 356, 20, self.FACE, self.LINE, "option")
        self.round(60, 298, 88, 326, 9, self.ACCENT if self.translate else self.BACK, self.ACCENT if self.translate else self.LINE, "option")
        if self.translate:
            self.canvas.create_line(*(v * self.k for v in (67, 312, 72, 318, 81, 306)), fill=self.ON_ACCENT, width=3 * self.k,
                                    capstyle="round", joinstyle="round", tags="option")
        self.text(290, self.say("Automatic translation"), 16, x=104, anchor="w")
        self.text(326, self.say("Downloads about 1 GB, keeps 270 MB.\nFor research only, not commercial use."), 13, self.SOFT, x=104, anchor="w")
        # The words of the option belong to it as well.
        for item in self.canvas.find_enclosed(*(v * self.k for v in (36, 264, 424, 360))):
            self.canvas.addtag_withtag("option", item)
        self.canvas.tag_bind("option", "<Button-1>", lambda _: self.switch())
        self.button(40, 420, 392, "Update" if APP.exists() else "Install", self.install, True)

    def switch(self):
        self.translate = not self.translate
        self.show_first()

    def show_ready(self, text="Ready. It is also in your application menu."):
        self.page()
        self.text(240, self.say(text), 15, self.SOFT)
        self.button(40, 420, 284, "Open Study", lambda: self.open(STUDY, "-m", "yomibento", "study"), True)
        self.button(40, 420, 344, "Open the overlay", lambda: self.open(config.OVERLAY))
        self.button(40, 420, 404, "Remove", self.ask)

    def open(self, *command):
        opened(*command)
        self.root.destroy()

    def ask(self):
        self.page()
        self.text(260, self.say("Remove Yomibento?\nYour words stay saved."))
        self.button(40, 222, 344, "Keep", self.show_ready, True)
        self.button(238, 420, 344, "Remove", self.remove)

    def progress(self, text, small=""):
        self.page()
        self.text(262, self.say(text), 16)
        self.round(40, 296, 420, 312, 8, self.FACE)
        self.round(40, 296, 40 + max(16, 380 * self.done), 312, 8, self.ACCENT)
        self.text(340, small, 13, self.SOFT)

    def work(self, job, after):
        """`job` runs beside the window and leaves what to show in a list."""
        self.busy, news = True, []

        def start():
            try:
                for item in job():
                    news.append(item)
            except OSError as error:
                news.extend([str(error), 1])

        def look():
            code = None
            while news:
                item = news.pop(0)
                if isinstance(item, int):
                    code = item
                else:
                    self.line(item)
            if code is None:
                self.root.after(100, look)
            else:
                self.busy = False
                after(code)
        threading.Thread(target=start, daemon=True).start()
        look()

    # How far it is when a line of install.py begins like this; a download's own tenths fill the space to the next.
    STEPS = [("Preparing Python", .03), ("Downloading jmdict", .05), ("Downloading kanjidic", .09), ("Building the dictionary", .1),
             ("Downloading kokoro", .2), ("Downloading jf_alpha", .32), ("Downloading onnxruntime", .33), ("Downloading det", .37),
             ("Downloading rec", .38), ("Downloading ipadic", .42), ("Building the word model", .45), ("Downloading ctranslate2", .5),
             ("Downloading model.bin", .55), ("Making the translation", .92), ("Ready", 1)]

    def line(self, line):
        for i, (start, share) in enumerate(self.STEPS):
            if line.startswith(start):
                tenths = int(line.rsplit(" ", 1)[-1][:-1]) if line.endswith("%") else 0
                end = self.STEPS[min(i + 1, len(self.STEPS) - 1)][1]
                self.done = max(self.done, share + (end - share) * tenths / 100)
        loading = line.startswith("Downloading")
        self.progress("Almost there…" if self.done >= .92 else "Downloading…" if loading else "Preparing…", line[:60] if loading else "")

    def install(self):
        self.done = 0.0
        self.progress("Preparing…")

        def job():
            place()
            yield from run(*([] if self.translate else ["--no-translation"]))

        def after(code):
            if code == 0:
                return self.show_ready()
            self.page()
            self.text(260, self.say("Something could not be installed.\nCheck your connection and try again."))
            self.button(40, 420, 344, "Try again", self.install, True)
        self.work(job, after)

    def remove(self):
        self.done = .5
        self.progress("Removing…")

        def after(_code):
            self.page()
            self.text(260, self.say("Removed. Your words are still saved."))
            self.button(40, 420, 344, "Close", self.close, True)
        self.work(lambda: (line for line in run("--remove") if isinstance(line, int)), after)


def main():
    arguments = sys.argv[1:]
    if set(arguments) - {"--install", "--no-translation", "--remove"} or arguments == ["--no-translation"]:
        sys.exit(__doc__)
    if arguments:
        return without_window(arguments)
    try:
        window = Window()
    except Exception as error:  # noqa: BLE001  (no display, most likely)
        sys.exit(f"No window could be opened ({error}).\n{__doc__}")
    window.root.mainloop()


if __name__ == "__main__":
    main()
