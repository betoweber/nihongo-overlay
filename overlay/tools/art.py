"""Brings the mascot's drawings into both programs.

python3 overlay/tools/art.py FOLDER   copies FOLDER's drawings to yomibento/web/art, then rebuilds
python3 overlay/tools/art.py          rebuilds overlay/art.blood from yomibento/web/art

Study shows the SVG files. The overlay has no SVG reader: its drawings are turned into art.blood, the
same paths as plain numbers. Only what these drawings use is understood; anything else stops here.
"""
import math
import re
import shutil
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "yomibento/web/art"
OUT = ROOT / "overlay/art.blood"
# The drawings the overlay shows: a head over the strip's edge and a whole body beside a message.
USED = [f"{kind}-{mood}" for kind in ("peek", "face") for mood in ("happy", "joy", "think", "oops")]
ROUND = ("stroke-linecap", "stroke-linejoin")  # every stroke is painted with round ends and joins
INHERITED = ("fill", "stroke", "stroke-width", *ROUND)
GEOMETRY = {"d", "cx", "cy", "r", "rx", "ry", "x", "y", "width", "height", "transform"}


def stop(why):
    sys.exit(f"art.py: {why}")


def times(a, b):
    """Two affine maps (a b c d e f, as in SVG), `b` first."""
    return (a[0] * b[0] + a[2] * b[1], a[1] * b[0] + a[3] * b[1], a[0] * b[2] + a[2] * b[3], a[1] * b[2] + a[3] * b[3],
            a[0] * b[4] + a[2] * b[5] + a[4], a[1] * b[4] + a[3] * b[5] + a[5])


def transform(text):
    matrix = (1, 0, 0, 1, 0, 0)
    for name, values in re.findall(r"(\w+)\s*\(([^)]*)\)", text):
        v = [float(n) for n in re.split(r"[\s,]+", values.strip())]
        if name == "translate":
            step = (1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0)
        elif name == "scale":
            step = (v[0], 0, 0, v[1] if len(v) > 1 else v[0], 0, 0)
        elif name == "rotate":
            c, s = math.cos(math.radians(v[0])), math.sin(math.radians(v[0]))
            step = (c, s, -s, c, 0, 0)
            if len(v) == 3:
                step = times((1, 0, 0, 1, v[1], v[2]), times(step, (1, 0, 0, 1, -v[1], -v[2])))
        elif name == "matrix":
            step = tuple(v)
        else:
            stop(f"transform {name}")
        matrix = times(matrix, step)
    return matrix


def path(d):
    """The path as M, L, C and Z steps with absolute points."""
    words = re.findall(r"[A-Za-z]|-?(?:\d+\.?\d*|\.\d+)(?:e-?\d+)?", d)
    steps, at, start, command, i = [], (0, 0), (0, 0), None, 0
    last = None  # the second control point of the curve just drawn, for S

    def take(n):
        nonlocal i
        values = [float(w) for w in words[i:i + n]]
        i += n
        return values

    while i < len(words):
        if words[i].isalpha():
            command = words[i]
            i += 1
            if command == "Z":
                steps.append(("Z",))
                at = start
                continue
        if steps and steps[-1] == ("Z",) and command != "M":
            steps.append(("M", at))
        control = None
        if command == "M":
            at = start = tuple(take(2))
            steps.append(("M", at))
            command = "L"
        elif command in ("L", "H", "V"):
            at = tuple(take(2)) if command == "L" else (take(1)[0], at[1]) if command == "H" else (at[0], take(1)[0])
            steps.append(("L", at))
        elif command in ("C", "S"):
            first = tuple(take(2)) if command == "C" else (2 * at[0] - last[0], 2 * at[1] - last[1]) if last else at
            v = take(4)
            control, at = (v[0], v[1]), (v[2], v[3])
            steps.append(("C", first, control, at))
        elif command == "Q":
            v = take(4)
            q, end = (v[0], v[1]), (v[2], v[3])
            steps.append(("C", tuple(a + (b - a) * 2 / 3 for a, b in zip(at, q)), tuple(a + (b - a) * 2 / 3 for a, b in zip(end, q)), end))
            at = end
        else:
            stop(f"path command {command}")
        last = control
    return steps


def oval(cx, cy, rx, ry):
    k = 0.5523
    return [("M", (cx + rx, cy)),
            ("C", (cx + rx, cy + ry * k), (cx + rx * k, cy + ry), (cx, cy + ry)),
            ("C", (cx - rx * k, cy + ry), (cx - rx, cy + ry * k), (cx - rx, cy)),
            ("C", (cx - rx, cy - ry * k), (cx - rx * k, cy - ry), (cx, cy - ry)),
            ("C", (cx + rx * k, cy - ry), (cx + rx, cy - ry * k), (cx + rx, cy)), ("Z",)]


def box(x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    if not r:
        return [("M", (x, y)), ("L", (x + w, y)), ("L", (x + w, y + h)), ("L", (x, y + h)), ("Z",)]
    k = r * (1 - 0.5523)
    return [("M", (x + r, y)), ("L", (x + w - r, y)), ("C", (x + w - k, y), (x + w, y + k), (x + w, y + r)),
            ("L", (x + w, y + h - r)), ("C", (x + w, y + h - k), (x + w - k, y + h), (x + w - r, y + h)),
            ("L", (x + r, y + h)), ("C", (x + k, y + h), (x, y + h - k), (x, y + h - r)),
            ("L", (x, y + r)), ("C", (x, y + k), (x + k, y), (x + r, y)), ("Z",)]


def colour(text):
    if text == "none":
        return -1
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", text):
        stop(f"colour {text}")
    return int(text[1:], 16)


def shapes(element, matrix, style, out):
    tag = element.tag.split("}")[-1]
    for name, value in element.attrib.items():
        if name in ROUND and value != "round" or tag != "svg" and name not in GEOMETRY and name not in INHERITED:
            stop(f"attribute {name}={value}")
    style = style | {k: v for k, v in element.attrib.items() if k in INHERITED}
    if "transform" in element.attrib:
        matrix = times(matrix, transform(element.get("transform")))
    if tag in ("svg", "g"):
        for child in element:
            shapes(child, matrix, style, out)
        return
    n = lambda key, usual=0: float(element.get(key, usual))
    if tag == "path":
        steps = path(element.get("d"))
    elif tag == "circle":
        steps = oval(n("cx"), n("cy"), n("r"), n("r"))
    elif tag == "ellipse":
        steps = oval(n("cx"), n("cy"), n("rx"), n("ry"))
    elif tag == "rect":
        steps = box(n("x"), n("y"), n("width"), n("height"), n("rx", element.get("ry", 0)))
    else:
        stop(f"element {tag}")
    fill, stroke = colour(style.get("fill", "#000000")), colour(style.get("stroke", "none"))
    a, b, c, d, e, f = matrix
    wide = float(style.get("stroke-width", 1)) * math.sqrt(abs(a * d - b * c)) if stroke >= 0 else 0
    words = ["B", str(fill), str(stroke), str(round(wide * 10))]
    for step in steps:
        words.append(step[0])
        for x, y in step[1:]:
            words += [str(round((a * x + c * y + e) * 10)), str(round((b * x + d * y + f) * 10))]
    out.append(" ".join(words))


def fits(name, drawn, width, height):
    """Nothing may reach outside the drawing's box, where it would be cut off: only a peeking head's
    legs may, below, behind the strip. Curves are judged by their control points, which hold them."""
    for shape in drawn:
        words = shape.split()
        half = int(words[3]) / 2
        numbers = [int(w) for w in words[4:] if not w.isalpha()]
        for x, y in zip(numbers[::2], numbers[1::2]):
            if x - half < 0 or y - half < 0 or x + half > width * 10 or y + half > height * 10 and not name.startswith("peek-"):
                stop(f"{name} reaches outside its viewBox near {x / 10} {y / 10}")


def read(name):
    root = ET.parse(WEB / f"{name}.svg").getroot()
    left, top, width, height = (float(v) for v in root.get("viewBox").split())
    if left or top or width != int(width) or height != int(height):
        stop(f"{name}: viewBox must start at 0 0 and be in whole units")
    out = []
    shapes(root, (1, 0, 0, 1, 0, 0), {}, out)
    fits(name, out, width, height)
    return int(width), int(height), " ".join(out) + " "  # the painter reads a number at the space after it


def main():
    if len(sys.argv) > 2:
        stop("give at most the folder of drawings")
    if len(sys.argv) == 2:
        found = sorted(Path(sys.argv[1]).glob("*.svg"))
        if not found:
            stop(f"no drawings in {sys.argv[1]}")
        WEB.mkdir(exist_ok=True)
        for file in found:
            shutil.copyfile(file, WEB / file.name)
        print(f"copied {len(found)} drawings to {WEB.relative_to(ROOT)}")
    names = ["".join(part.title() for part in name.split("-")) for name in USED]
    drawn = [read(name) for name in USED]
    lines = ["/// The mascot's drawings for the strip, written by tools/art.py from yomibento/web/art. Do not edit.",
             "///",
             "/// Each shape is `B fill stroke width` (colours as numbers, -1 for none) and its outline in M, L, C",
             "/// and Z steps. Lengths are in tenths of the drawing's own units.",
             "namespace yomibento.overlay", "",
             "@derive(Copy, Eq)", f"pub enum Art {{ {', '.join(names)} }}", "",
             "/// The drawing's own width and height.",
             "pub fn Art.size(a: Art) -> (i64, i64) {", "    match a {"]
    lines += [f"        .{n} => ({w}, {h})" for n, (w, h, _) in zip(names, drawn)]
    lines += ["    }", "}", "", "pub fn Art.shapes(a: Art) -> str {", "    match a {"]
    lines += [f'        .{n} => "{data}"' for n, (_, _, data) in zip(names, drawn)]
    lines += ["    }", "}", ""]
    OUT.write_text("\n".join(lines), "utf-8", newline="\n")
    print(f"wrote {OUT.relative_to(ROOT)}: {OUT.stat().st_size} bytes, {len(USED)} drawings")


main()
