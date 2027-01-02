"""Writes the download page from src/: index.html, pt.html, site.css and site.js.

python site/build.py            after a change in src/ or in the app's themes
python site/build.py --fonts    also cuts the Japanese font to the letters in use (needs fonttools, brotli and Noto Sans CJK)

In page.html, {{English|Português}} is a text in both languages. The colours are the app's: yomibento/web/app.css for the
page and overlay/scene.blood for the strip to try. The pictures in img/ show the real strip and the real Study.
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC, ROOT = HERE / "src", HERE.parent
CJK = "/usr/share/fonts/noto-cjk/NotoSansCJK-{}.ttc"
COPY = ('<button type="button" aria-label="{{Copy|Copiar}}"><svg class="i" viewBox="0 0 24 24" aria-hidden="true"><rect x="8" y="8" width="12" '
        'height="12" rx="3"/><path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2"/></svg></button>')
WAVE = (18, 34, 62, 88, 54, 30, 70, 100, 76, 44, 26, 58, 36, 16)


def tile(word):
    if "r" not in word:
        return f'<span><small></small><b>{word["w"]}</b></span>'
    return (f'<button type="button" aria-expanded="false" style="--k:var(--{word["k"]})"><small>{word["r"]}</small><b>{word["w"]}</b>'
            f'<small class="ro">{word["ro"]}</small></button>')


# The steps as the app gives them for the verb of the line (reader/ladder.blood).
VERB = (("救ってくれ", "ない", "negative|negativo", "not rescue (for me)"), ("救", "ってくれる", "do for me|fazer para mim", "rescue (for me)"),
        ("救う", "", "in the dictionary|no dicionário", "rescue"))


def step(stays, leaves, rule, meaning):
    """One letter to a box, always in the same column: what leaves is left empty below."""
    boxes = [f"<i>{c}</i>" for c in stays] + [f'<i class="out">{c}</i>' for c in leaves]
    boxes += ["<i></i>"] * (7 - len(boxes))
    ending = f'<em lang="ja">{leaves}</em> ' if leaves else ""
    return f'<li{"" if leaves else ' class="base"'}><b class="boxes" lang="ja" role="img" aria-label="{stays + leaves}">{"".join(boxes)}</b><p><span lang="en">{meaning}</span><small>{ending}{{{{{rule}}}}}</small></p></li>'


def pages(words):
    themes = dict(re.findall(r'\["(\w+)", msg\("(\w+)"\)', (ROOT / "yomibento/web/looks.js").read_text("utf-8")))
    portuguese = (ROOT / "yomibento/web/pt.js").read_text("utf-8")
    looks = "".join(f'<button type="button" data-is="{key}" aria-pressed="false"><span class="swatch" data-look="{key}" aria-hidden="true"></span>'
                    "{{" + name + "|" + re.search(f'"{name}": "(.*?)"', portuguese)[1] + "}}</button>" for key, name in themes.items())
    # The systems' logos (third_party/NOTICES.md), once: the buttons point at them.
    logos = '<svg hidden aria-hidden="true">' + "".join(f'<symbol id="logo-{f.stem}" viewBox="0 0 24 24">{re.search("<path.*/>", f.read_text("utf-8"))[0]}</symbol>'
                                                       for f in sorted((SRC / "logos").glob("*.svg"))) + "</svg>\n"
    text = (SRC / "page.html").read_text("utf-8").replace("TILES", "".join(map(tile, words))).replace("COPY", COPY).replace("VERB", "".join(step(*s) for s in VERB)).replace("LOOKS", looks).replace("LOGOS", logos)
    for n, (name, language) in enumerate((("index.html", "en"), ("pt.html", "pt"))):
        page = re.sub(r"\{\{(.*?)\|(.*?)\}\}", lambda m: m[n + 1], text, flags=re.S)
        # Without JavaScript the pictures are the usual theme's.
        page = re.sub(r'<img ([^>]*?)data-shot="([\w-]+)"( data-mode)?', lambda m: f'<img {m[1]}src="img/{m[2]}-grape-{"light-" if m[3] else ""}{language}.webp" '
                      f'data-shot="{m[2]}"{m[3] or ""}', page)
        yield name, page


def style():
    app = (ROOT / "yomibento/web/app.css").read_text("utf-8")
    sheets = []
    for name, colours in re.findall(r'theme\("(\w+)".*?Colors \{(.*?)\}\)', (ROOT / "overlay/scene.blood").read_text("utf-8"), re.S):
        c = {k: "#" + v.lower() for k, v in re.findall(r"(\w+): 0x(\w+)", colours)}
        sheets.append(f":root[data-look={name}] .sheet{{" + ";".join(f"--{short}:{c[long]}" for short, long in (
            ("panel", "panel"), ("rim", "rim"), ("sc", "card"), ("sink", "ink"), ("ssoft", "soft"), ("sp", "primary"), ("son", "on_primary"), ("sro", "romaji"),
            ("n", "noun"), ("v", "verb"), ("o", "other"), ("pa", "particle"), ("good", "good"))) + "}")
    bars = "".join(f".wave i:nth-child({n + 1}){{--h:{h}}}" for n, h in enumerate(WAVE))
    fonts = '@font-face{font-family:Fredoka;font-weight:600;font-display:swap;src:url(fredoka.woff2) format("woff2")}\n' + "".join(
        f'@font-face{{font-family:"Ukiwa JP";font-weight:{w};font-display:swap;src:url(jp-{w}.woff2) format("woff2")}}\n' for w in (400, 700))
    return fonts + app[app.index("/* Light or dark"):app.index(":root{--round")] + (SRC / "site.css").read_text("utf-8").replace("SHEETS", "\n".join(sheets) + "\n" + bars)


def build():
    """The name and the text of each file."""
    words = json.loads((SRC / "words.json").read_text("utf-8"))
    data = [{k: v for k, v in word.items() if k != "ro"} for word in words if "r" in word]
    return {**dict(pages(words)), "site.css": style(), "site.js": (SRC / "site.js").read_text("utf-8").replace("DATA", json.dumps(data, ensure_ascii=False))}


def letters(files):
    """The Japanese ones, which the page's own font has to have."""
    return "".join(sorted({c for name in ("index.html", "pt.html", "site.js") for c in files[name] if ord(c) > 0x2FFF}))


def main():
    files = build()
    for name, text in files.items():
        (HERE / name).write_text(text, "utf-8", newline="\n")
    if "--fonts" in sys.argv:
        for weight, name in ((400, "Regular"), (700, "Bold")):
            subprocess.run([sys.executable, "-m", "fontTools.subset", CJK.format(name), "--font-number=0", "--flavor=woff2", "--layout-features=",
                            f"--text={letters(files)}", f"--output-file={HERE / f'jp-{weight}.woff2'}"], check=True)
        (SRC / "letters.txt").write_text(letters(files) + "\n", "utf-8", newline="\n")
        shutil.copyfile(ROOT / "yomibento/web/fredoka.woff2", HERE / "fredoka.woff2")


if __name__ == "__main__":
    main()
