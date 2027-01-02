"""A full-screen X11 window that looks busy, so the strip can be judged over it."""
import random, sys, tkinter

# Usage: game.py [bottom|top|middle] [long] [hold|grab|both] [picture.png]
# hold keeps the mouse as games do that run through Wine or Proton: it lets go while another program has the keyboard, and
# takes it again after that. grab never lets go of it, and both keeps the keyboard too. Every click and key it hears is
# printed.
place = sys.argv[1] if len(sys.argv) > 1 else "bottom"
box = {"top": 0.05, "middle": 0.39, "bottom": 0.72}[place]
text = "勇者よ、この村を救ってくれないか。"
if "long" in sys.argv:
    text += "\n東の洞窟に住む魔物が、毎晩畑を荒らしているのだ。"

random.seed(7)
root = tkinter.Tk()
root.title("game")
root.attributes("-fullscreen", True)
w, h = root.winfo_screenwidth(), root.winfo_screenheight()
c = tkinter.Canvas(root, width=w, height=h, highlightthickness=0, bg="#6fb7e8")
c.pack()
picture = next((a for a in sys.argv if a.endswith(".png")), None)
if picture:
    shown = tkinter.PhotoImage(file=picture)
    c.create_image(0, 0, image=shown, anchor="nw")
else:
    c.create_rectangle(0, h * 0.55, w, h, fill="#4f9e4a", width=0)
    for _ in range(260):
        x, y, r = random.randrange(w), random.randrange(int(h * 0.4), h), random.randrange(8, 60)
        c.create_oval(x - r, y - r, x + r, y + r, fill=random.choice(["#2f6b33", "#e8d27a", "#ffffff", "#8a5a34", "#d9573f"]), width=0)
    c.create_rectangle(w * 0.2, h * box, w * 0.8, h * (box + 0.22), fill="#0b1030", outline="#ffffff", width=4)
    c.create_text(w * 0.5, h * (box + 0.11), text=text, fill="white", font=("sans-serif", 28))


def keep(way):
    """Holds the mouse from a connection of its own, on the game's window."""
    import ctypes as c
    x = c.CDLL("libX11.so.6")
    x.XOpenDisplay.restype = c.c_void_p
    d, none = c.c_void_p(x.XOpenDisplay(None)), c.c_ulong(0)
    window = c.c_ulong(int(root.wm_frame(), 16))
    dot = (c.c_char * 1)()
    empty = c.c_ulong(x.XCreateBitmapFromData(d, window, dot, 1, 1))
    hidden = c.c_ulong(x.XCreatePixmapCursor(d, empty, empty, (c.c_char * 16)(), (c.c_char * 16)(), 0, 0))
    event = (c.c_char * 192)()

    def take():
        return x.XGrabPointer(d, window, 0, 4 | 8 | 64, 1, 1, window, hidden, none) == 0

    # Who has the keyboard.
    x.XSelectInput(d, window, c.c_long(0x200000))
    held, mine = take(), True
    if way == "both":
        x.XGrabKeyboard(d, window, 0, 1, 1, none)

    def look():
        nonlocal held, mine
        while x.XPending(d):
            x.XNextEvent(d, event)
            kind, mode = int.from_bytes(event[0:4], "little"), int.from_bytes(event[40:44], "little")
            detail = int.from_bytes(event[84:88], "little")
            if kind in (2, 3, 4, 5):
                print({2: "key", 3: "key up", 4: "click", 5: "click up"}[kind], detail, flush=True)
            # Another program took the keyboard, or gave it back.
            if way == "hold" and kind == 10:
                mine = False
                x.XUngrabPointer(d, none)
                held = False
            if way == "hold" and kind == 9:
                mine = True
        if mine and not held:
            held = take()
        x.XFlush(d)
        root.after(20, look)

    look()


root.bind("<Key>", lambda e: print("key", e.keysym, flush=True))
root.bind("<KeyRelease>", lambda e: print("key up", e.keysym, flush=True))
for way in ("hold", "grab", "both"):
    if way in sys.argv:
        root.config(cursor="none")
        root.after(500, keep, way)
root.mainloop()
