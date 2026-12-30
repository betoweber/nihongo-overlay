"""A full-screen X11 window that looks busy, so the strip can be judged over it."""
import random, sys, tkinter

# Usage: game.py [bottom|top|middle] [long] [grab]: grab holds the mouse, as some games do.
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
c.create_rectangle(0, h * 0.55, w, h, fill="#4f9e4a", width=0)
for _ in range(260):
    x, y, r = random.randrange(w), random.randrange(int(h * 0.4), h), random.randrange(8, 60)
    c.create_oval(x - r, y - r, x + r, y + r, fill=random.choice(["#2f6b33", "#e8d27a", "#ffffff", "#8a5a34", "#d9573f"]), width=0)
c.create_rectangle(w * 0.2, h * box, w * 0.8, h * (box + 0.22), fill="#0b1030", outline="#ffffff", width=4)
c.create_text(w * 0.5, h * (box + 0.11), text=text, fill="white", font=("sans-serif", 28))
if "grab" in sys.argv:
    root.after(300, root.grab_set_global)
root.mainloop()
