"""Writes the download page from src/: index.html, pt.html, site.css and site.js.

python site/build.py            after a change in src/ or in the app's themes
python site/build.py --fonts    also cuts the Japanese font to the letters in use (needs fonttools, brotli and Noto Sans CJK)

In page.html, {{English|Português}} is a text in both languages. The colours are the app's: yomibento/web/app.css for the
page and overlay/scene.blood for the strip to try. The strip and its cards are written here, after the app's; the phone in img/ is
a picture of the real Study, and voice/ has the app's own voice.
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
MEANING = "Hero, won’t you save this village?"
# The steps as the app gives them for the verb of the line (reader/ladder.blood).
VERB = (("救ってくれ", "ない", "negative|negativo", "not rescue (for me)", "sukuttekurenai"), ("救", "ってくれる", "do for me|fazer para mim", "rescue (for me)", "sukuttekureru"),
        ("救う", "", "dictionary|dicionário", "rescue", "sukuu"))


def icon(path):
    return f'<svg class="i" viewBox="0 0 24 24" aria-hidden="true"><path d="{path}"/></svg>'


ARROW, AGAIN = icon("M4 12h15M14 7l5 5-5 5"), icon("M12 5a7.500 7.500 0 1 0 6.500 3.800M12 1.800L15.500 5 12 8.200")
MORE = '<svg class="i" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 12h.01M12 12h.01M18 12h.01" stroke-width="3.500"/></svg>'
OPEN = icon("M8 10l4 4 4-4")
SPEAK = icon("M11 5L6 9H3v6h3l5 4V5zM15.5 8.5a5 5 0 0 1 0 7M18.5 6a8.5 8.5 0 0 1 0 12")
SAVE, DONE = icon("M5 4h11l4 4v11a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1zM8.5 4v4.5h6V4M8 20v-6h8v6"), icon("M5 12.5l4.5 4.5L19 7.5")
BOOK, CLOSE = icon("M12 7C10 5 7 5 4 5v13c3 0 6 0 8 2 2-2 5-2 8-2V5c-3 0-6 0-8 2zM12 7v13"), icon("M6 6l12 12M18 6L6 18")
SHEETS_ICON = '<svg class="i" viewBox="0 0 24 24" aria-hidden="true"><rect x="9" y="9" width="11" height="11" rx="3"/><path d="M15 6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v7a2 2 0 0 0 2 2"/></svg>'


def both(english, portuguese=None):
    return "{{" + english + "|" + (portuguese or english) + "}}"


def step(stays, leaves, rule, meaning, sound, live=True):
    """One letter to a box, always in the same column: what leaves is left empty below."""
    boxes = [f"<i>{c}</i>" for c in stays] + [f'<i class="out">{c}</i>' for c in leaves]
    boxes += ["<i></i>"] * (7 - len(boxes))
    ending = f'<em lang="ja">{leaves or "辞書形"}</em> '
    word = f"{both('Listen', 'Ouvir')}: {stays + leaves}"
    hear = f'<button type="button" class="round" data-say="{sound}" title="{word}" aria-label="{word}">{SPEAK}</button>' if live else f'<span class="round">{SPEAK}</span>'
    return (f'<li{"" if leaves else ' class="base"'}><b class="boxes" lang="ja" role="img" aria-label="{stays + leaves}">{"".join(boxes)}</b>'
            f'{ARROW}<p><span lang="en">{meaning}</span><small>{ending}{both(*rule.split("|"))}</small></p>{hear}</li>')


class Scene:
    """What the app draws over a game. `live` can be used; otherwise it is a picture, with the card of the word number `picked`."""

    def __init__(self, words, live, picture="village", who="村長", picked=0):
        self.words, self.live, self.picture, self.who, self.picked = words, live, picture, who, picked
        self.line = "".join(w["w"] for w in words)

    def button(self, content, label, more="", cls=""):
        if not self.live:
            return f'<span class="{cls}">{content}</span>'
        return f'<button type="button" class="{cls}" title="{label}" aria-label="{label}" {more}>{content}</button>'

    def speaker(self, sound, word):
        return self.button(SPEAK, f"{both('Listen', 'Ouvir')}: {word}", f'data-say="{sound}"', "round")

    def tile(self, n, word, on):
        if "k" not in word:
            return f'<span class="w dot"><small></small><b>{word["w"]}</b><small></small></span>'
        face = f'<small>{word.get("r", "")}</small><b>{word["w"]}</b><small class="ro">{word["ro"]}</small>'
        style = f'style="--k:var(--{word["k"]})"'
        if self.live:
            return f'<button type="button" class="w" data-pick="{n}" aria-expanded="false" {style}>{face}</button>'
        return f'<span class="w{" on" if on else ""}" {style}>{face}</span>'

    def strip(self, picked=True, told=True):
        tools = (f'<div class="tools">{self.speaker("line", self.line)}{self.button(SHEETS_ICON, both("Copy the line", "Copiar a fala"), "data-copy", "round")}<i></i>{self.button(AGAIN, both("Read again", "Ler de novo"), "data-again data-go=1", "round")}'
                 + self.button(BOOK, "Ukiwa Study", "data-go=4", "round book")
                 + (f'<a class="round" href="#fit" title="{both("Settings", "Configurações")}" aria-label="{both("Settings", "Configurações")}">{MORE}</a>' if self.live else f'<span class="round">{MORE}</span>')
                 + "<i></i>" + self.button(CLOSE, both("Close", "Fechar"), "data-go=0", "round") + "</div>")
        turn = '<span lang="ja">あ</span><svg viewBox="0 0 12 12" aria-hidden="true"><path d="M6 1v9M2.500 6.500L6 10l3.500-3.500"/></svg><b>A</b>'
        tiles = ""
        for n, w in enumerate(self.words):
            tile, mark = self.tile(n, w, picked and n == self.picked), "k" not in w
            if not mark and n + 1 < len(self.words) and "k" not in self.words[n + 1]: tile = '<span class="end">' + tile  # a 。 never starts a row
            tiles += tile + ("</span>" if mark else "")
        return (f'<div class="strip sheet">{f'<p class="meaning" lang="en">{MEANING}</p>' if told else ""}<div class="row"><div class="tiles" lang="ja">{tiles}</div>'
                + self.button(turn, both("Translation", "Tradução"), 'data-translate aria-pressed="false"', "turn") + f"</div>{tools}</div>")

    def card(self, n, word, kept):
        keep = f'<span>{SAVE}<b lang="ja">保存</b></span><span>{DONE}<b lang="ja">保存済み</b></span>'
        verb, reading = "base" in word, f'<small lang="ja">{word.get("r", "")}</small>'
        rows = [f'<div class="top"><b lang="ja">{word["w"]}</b>{"" if verb else reading}{self.speaker(word["ro"], word["w"])}'
                f'{self.button(keep, both("Save", "Salvar"), "data-keep", "keep" + (" kept" if kept else ""))}</div>'
                f'<div class="sort"><span class="kind" style="--k:var(--{word["k"]})"><span lang="ja">{word["jp"]}</span> {both(*word["kind"])}</span>'
                f'{reading + "<small>" + both(*word["of"]) + "</small>" if verb else ""}</div>']
        if verb:
            rows.append(f'<ol class="small">{"".join(step(*s, self.live) for s in VERB)}</ol>')
        rows.append(f'<p class="means">{both(*word["say"])}</p>')
        if "example" in word:
            rows.append(f'<p class="example"><span lang="ja">{word["example"][0]}</span><span lang="en">{word["example"][1]}</span></p>')
        if "kanji" in word:
            shown = "".join(f'<li><b lang="ja">{k}</b><span>{means}<small lang="ja">{read}</small></span></li>' for k, means, read in word["kanji"])
            closed = [("漢字", "・".join(k for k, *_ in word["kanji"]), shown)]
            if "also" in word:
                closed.append(("意味", "+1", f'<li class="sense">{both(*word["also"])}</li>'))
            rows.append('<div class="more">' + "".join(
                f'<details name="card-{n}"><summary><small lang="ja">{title}</small><span lang="ja">{what}</span>{OPEN}</summary><ul>{inside}</ul></details>' if self.live
                else f'<span class="closed"><small lang="ja">{title}</small><span lang="ja">{what}</span>{OPEN}</span>' for title, what, inside in closed) + "</div>")
        return f'<div class="card sheet" data-card="{n}"{" hidden" if self.live else ""}>{"".join(rows)}</div>'

    def review(self, n, word):
        kept = word.get("base", word)
        front = f'<ruby>{kept["w"]}<rt>{kept["r"]}</rt></ruby>' if "r" in kept else kept["w"]
        line = "".join(f"<mark>{w['w']}</mark>" if w is word else w["w"] for w in self.words)
        return (f'<div class="review" data-card="{n}"{" hidden" if self.live else ""}><p class="front" lang="ja">{front}</p><p class="met" lang="ja">{line}</p>'
                f'<p class="how">{self.speaker(kept["ro"], kept["w"])}<span>{kept["ro"]}</span></p><p class="means">{both(*word["say"])}</p><p class="auto" lang="en">{MEANING}</p></div>')

    def html(self, step, cls="", tall=True):
        used = [(n, w) for n, w in enumerate(self.words) if "k" in w and (self.live or n == self.picked)]
        source = '<source media="(max-width:700px)" srcset="img/village-tall.webp">' if tall else ""
        keys = '<span class="keys"><kbd>Shift</kbd><kbd>F8</kbd></span>'
        keys = self.button(keys, both("Open the strip", "Abrir a faixa"), "data-go=1", "press")
        over = self.strip(step > 2) + "".join(self.card(n, w, step == 4 and not self.live) for n, w in used)
        return (f'<div class="scene {cls}" data-step="{step}"{" data-live" if self.live else " aria-hidden=true"}><picture>{source}<img src="img/{self.picture}.webp" alt="" width="1920" height="1080"></picture>'
                f'<div class="view"><div class="say" lang="ja"><i>{self.who}</i><span>{self.line}</span></div>{keys}<div class="over">{over}</div>{"".join(self.review(n, w) for n, w in used) if self.live or step == 5 else ""}</div></div>')


def places():
    """The strip over each of the other things with Japanese in them."""
    for name, words in json.loads((SRC / "places.json").read_text("utf-8")).items():
        if name == "shop":
            continue
        yield name, Scene(words, False).strip(False, False)


def pages(words):
    themes = dict(re.findall(r'\["(\w+)", msg\("(\w+)"\)', (ROOT / "yomibento/web/looks.js").read_text("utf-8")))
    portuguese = (ROOT / "yomibento/web/pt.js").read_text("utf-8")
    looks = "".join(f'<button type="button" data-is="{key}" aria-pressed="false"><span class="swatch" data-look="{key}" aria-hidden="true"></span>'
                    + both(name, re.search(f'"{name}": "(.*?)"', portuguese)[1]) + "</button>" for key, name in themes.items())
    # Other people's logos (third_party/NOTICES.md), once: the buttons point at them.
    logos = '<svg hidden aria-hidden="true">' + "".join(f'<symbol id="logo-{f.stem}" viewBox="0 0 24 24">{re.search("<path.*/>", f.read_text("utf-8"))[0]}</symbol>'
                                                       for f in sorted((SRC / "logos").glob("*.svg"))) + "</svg>\n"
    still, live = Scene(words, False), Scene(words, True)
    text = (SRC / "page.html").read_text("utf-8")
    steps = re.findall(r"<!-- step -->(.*?)<!-- /step -->", text, re.S)
    text = re.sub(r"<!-- step -->.*<!-- /step -->\n", "", text, flags=re.S)
    names = [re.search(r'<span lang="ja">(.*?)</span>', step)[1] for step in steps]
    parts = {"COPY": COPY, "LOOKS": looks, "LOGOS": logos, "HERO": Scene(json.loads((SRC / "places.json").read_text("utf-8"))["shop"], False, "shop", "店主", 1).html(3, "hero-scene", tall=False), "LIVE": live.html(1), "STRIP": still.strip(), "VERB": "".join(step(*s) for s in VERB),
             "TELLS": "".join(f'<div class="tell">{step}</div>' for step in steps),
             "RAIL": "".join(f'<button type="button" data-go="{n}" lang="ja">{name}</button>' for n, name in enumerate(names)),
             "WALK": "".join(f'<li><div class="tell">{step}</div>{still.html(n + 1)}</li>' for n, step in enumerate(steps))}
    parts |= {f"STRIP-{name}": strip for name, strip in places()}
    for name, part in sorted(parts.items(), key=lambda p: -len(p[0])):
        text = text.replace(name, part)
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
        # The dictionary's form is yellow on a dark strip and brown on a light one, as in overlay/layout.blood.
        light = int(c["panel"][1:3], 16) > 128
        c |= {"found": c["warn" if light else "primary"], "base": c["ink" if light else "primary"], "goes": c["primary" if light else "ink"]}
        sheets.append(f":root[data-look={name}] .sheet{{" + ";".join(f"--{short}:{c[long]}" for short, long in (
            ("panel", "panel"), ("rim", "rim"), ("sc", "card"), ("sink", "ink"), ("ssoft", "soft"), ("sp", "primary"), ("son", "on_primary"), ("sro", "romaji"),
            ("n", "noun"), ("v", "verb"), ("o", "other"), ("pa", "particle"), ("good", "good"), ("kana", "kana"), ("sl", "line"), ("mk", "on_mark"), ("found", "found"), ("base", "base"), ("goes", "goes"))) + "}")
    fonts = '@font-face{font-family:Fredoka;font-weight:600;font-display:swap;src:url(fredoka.woff2) format("woff2")}\n' + "".join(
        f'@font-face{{font-family:"Ukiwa JP";font-weight:{w};font-display:swap;src:url(jp-{w}.woff2) format("woff2")}}\n' for w in (400, 700))
    return fonts + app[app.index("/* Light or dark"):app.index(":root{--round")] + (SRC / "site.css").read_text("utf-8").replace("SHEETS", "\n".join(sheets))


def build():
    """The name and the text of each file."""
    words = json.loads((SRC / "words.json").read_text("utf-8"))
    return {**dict(pages(words)), "site.css": style(), "site.js": (SRC / "site.js").read_text("utf-8")}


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
