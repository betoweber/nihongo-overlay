"""A stand-in for a game: red, green and blue stripes on an X11 window, a bar that moves, and a count.

game.py FOLDER [window|tree]: the count goes to FOLDER/game; with `tree`, a child process counts in
FOLDER/child; with `window`, it is not full screen.
"""
import ctypes
import os
import sys
import time

folder, mode = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else ""


def note(name, n):
    with open(os.path.join(folder, name + ".new"), "w") as f:
        f.write(f"{os.getpid()} {n}\n")
    os.replace(os.path.join(folder, name + ".new"), os.path.join(folder, name))


if mode == "tree" and os.fork() == 0:
    parent, n = os.getppid(), 0
    while os.getppid() == parent:
        n += 1
        note("child", n)
        time.sleep(0.05)
    os._exit(0)

x = ctypes.CDLL("libX11.so.6")
x.XOpenDisplay.restype = ctypes.c_void_p
for f in ("XDefaultRootWindow", "XCreateSimpleWindow", "XInternAtom", "XCreateGC"):
    getattr(x, f).restype = ctypes.c_ulong
d = ctypes.c_void_p(x.XOpenDisplay(None))
root = ctypes.c_ulong(x.XDefaultRootWindow(d))
width, height = (400, 300) if mode == "window" else (x.XDisplayWidth(d, 0), x.XDisplayHeight(d, 0))
w = ctypes.c_ulong(x.XCreateSimpleWindow(d, root, 0, 0, width, height, 0, ctypes.c_ulong(0), ctypes.c_ulong(0)))


def atom(name):
    return ctypes.c_ulong(x.XInternAtom(d, name.encode(), 0))


def words(prop, kind, *values):
    data = (ctypes.c_ulong * len(values))(*values)
    x.XChangeProperty(d, w, atom(prop), ctypes.c_ulong(kind), 32, 0, data, len(values))


x.XStoreName(d, w, b"Test game")
x.XChangeProperty(d, w, atom("WM_CLASS"), ctypes.c_ulong(31), 8, 0, b"testgame\0TestGame\0", 18)
words("_NET_WM_PID", 6, int(os.environ.get("GAME_CLAIMS", os.getpid())))
if mode != "window":
    words("_NET_WM_STATE", 4, atom("_NET_WM_STATE_FULLSCREEN").value)
x.XMapRaised(d, w)
gc = ctypes.c_ulong(x.XCreateGC(d, w, ctypes.c_ulong(0), None))


def fill(colour, left, top, wide, tall):
    x.XSetForeground(d, gc, ctypes.c_ulong(colour))
    x.XFillRectangle(d, w, gc, left, top, wide, tall)


n = 0
while True:
    n += 1
    third = width // 3
    for i, colour in enumerate((0xFF0000, 0x00FF00, 0x0000FF)):
        fill(colour, i * third, 0, third, height - 100)
    fill(0, 0, height - 100, width, 100)
    fill(0xFFFFFF, n * 8 % width, height - 100, 40, 100)
    x.XFlush(d)
    note("game", n)
    time.sleep(0.05)
