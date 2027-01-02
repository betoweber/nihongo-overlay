"""Kana into kanji, for the keyboard on the screen: what a phone offers above its keys.

Nothing but the dictionary is asked: whole words and their conjugated forms, a sentence cut into them, the words that
begin like this, and single kanji by their reading.
"""
import functools
import json

from . import dictionary
from .kana import hiragana

LONGEST = 12  # kana of a word that is looked for inside a sentence
ROWS = {"う": "わいえおっ", "く": "かきけこい", "ぐ": "がぎげごい", "す": "さしせそし", "つ": "たちてとっ",
        "ぬ": "なにねのん", "ぶ": "ばびべぼん", "む": "まみめもん", "る": "らりれろっ"}
# After the stem of each kind: ない, ます, the て-form.
NOT = ("ない", "なかった", "なくて", "なく", "ないで", "なければ", "ず")
POLITE = ("ます", "ました", "ません", "ませんでした", "ましょう", "ましょうか", "たい", "たかった", "たくない", "ながら", "なさい", "そう", "すぎる", "やすい", "にくい", "に", "")
DONE = ("", "た", "たら", "たり", "て", "ても", "てから", "ている", "ていた", "ています", "ていました", "ていない", "ていません", "てる", "てた", "てない",
        "てください", "てくれ", "てくれない", "てくれる", "てしまう", "てしまった", "てみる", "てみたい", "てほしい", "ておく")[1:]
VOICED = tuple({"た": "だ", "て": "で"}[e[0]] + e[1:] for e in DONE)
ALONE = ("る", "た", "て", "ます", "ました", "ません", "ない", "なかった")
ADJECTIVE = ("い", "く", "くて", "くない", "くなかった", "くなる", "くなった", "かった", "かったら", "ければ", "さ", "そう", "すぎる", "いです", "かったです")
# What holds a sentence together stays in kana.
SMALL = frozenset("""は が を に で と も の へ や か ね よ な から まで より だけ しか など ので のに けど けれど でも では には とは にも とか って ば
    です でした だ だった でしょう だろう じゃない ではない ない なかった じゃ ます する します した しました して している しています しない しません したい しよう できる
    いる います いた いました いない ある あります あった ありました ありません なる なります なった なりました
    この その あの どの これ それ あれ どれ ここ そこ あそこ どこ こう そう ああ どう いつ なぜ また まだ もう とても もっと ちょっと
    こと もの とき ため よう ください ありがとう こんにちは おはよう さん ちゃん くん たち""".split())

# Of the words that sound the same, the one meant most of the time.
USUAL = frozenset("""いく行く いう言う くる来る みる見る きく聞く かく書く あう会う かう買う よむ読む はなす話す つかう使う まつ待つ もつ持つ きる切る
    きる着る かえる帰る ねる寝る でる出る たつ立つ のむ飲む おもう思う いい良い よい良い いま今 ひ日 ひと人 め目 て手 ひ火 き木 あめ雨 かわ川 みず水
    はし橋 かみ紙 かみ神 はな花 はな鼻 ほん本 わたし私 とき時 すくう救う まち町 むら村 しろ城 けん剣 てき敵 おう王 まおう魔王 ゆうしゃ勇者
    ひめ姫 くすり薬 かぎ鍵 りゅう竜 きょう今日 あした明日""".split())


@functools.cache
def conjugated():
    """(ending, the dictionary form's ending, kinds of word it goes with), the longest endings first."""
    out = {}

    def add(ending, plain, kinds):
        out.setdefault((ending, plain), set()).update(kinds)
    for rest in NOT + POLITE + DONE + ("られる", "られた", "られない", "させる", "よう", "ろ", "れば"):
        add(rest, "る", ("v1", "v1-s"))
    for plain, (a, i, e, o, sound) in ROWS.items():
        kinds = ["v5" + {"う": "u", "く": "k", "ぐ": "g", "す": "s", "つ": "t", "ぬ": "n", "ぶ": "b", "む": "m", "る": "r"}[plain]]
        usual = kinds + ["v5k-s"] if plain == "く" else kinds
        for rest in NOT + ("れる", "れた", "せる"):
            add(a + rest, plain, usual)
        for rest in POLITE:
            add(i + rest, plain, usual)
        for rest in ALONE:
            add(e + rest, plain, usual)
        add(e + "ば", plain, usual)
        add(e, plain, usual)
        add(o + "う", plain, usual)
        for rest in VOICED if plain in "ぐぬぶむ" else DONE:
            add(sound + rest, plain, kinds)
    for rest in DONE:
        add("っ" + rest, "く", ("v5k-s",))
    for stem, endings in (("き", POLITE + DONE), ("こ", NOT + ("られる", "させる", "よう", "い")), ("くれ", ("ば",))):
        for rest in endings:
            add(stem + rest, "くる", ("vk",))
    for rest in ADJECTIVE[1:]:
        add(rest, "い", ("adj-i",))
    return sorted(((e, p, frozenset(k)) for (e, p), k in out.items() if e), key=lambda x: -len(x[0]))


@functools.lru_cache(4096)
def words(kana):
    """The dictionary's words that are read so, the likeliest first: (cost, written, entry). Written in kana where that is usual."""
    rows = dictionary.rows_of("SELECT entry, max(common) FROM forms WHERE text=? GROUP BY entry ORDER BY 2 DESC, entry LIMIT 24", (kana,))
    out = []
    for number, common in rows:
        e = dictionary.entry(number)
        if kana not in map(hiragana, e["kana"]):
            continue
        first = e["senses"][0]
        plain = not e["kanji"] or "uk" in first["misc"]
        reading = next(k for k in e["kana"] if hiragana(k) == kana)
        cost = (0 if common else 6) + (0 if any(s["example"] for s in e["senses"]) else 2) + (0 if hiragana(e["kana"][0]) == kana else 3)
        if e["kanji"] and kana + e["kanji"][0] in USUAL:
            cost = -2
        cost += min(sum(school(c) for c in (reading if plain else e["kanji"][0])), 4)
        out.append((cost, reading if plain else e["kanji"][0], e))
        if plain and e["kanji"]:
            out.append((cost + 3, e["kanji"][0], e))
    return sorted(out, key=lambda w: w[0])


@functools.lru_cache(4096)
def school(char):
    """How late in school a kanji is learned: 0 to 2, and 2 for one that is not."""
    if not dictionary.is_kanji_form(char):
        return 0
    grade = (dictionary.kanji(char) or {}).get("grade")
    return 2 if not grade or grade > 8 else grade / 4


@functools.lru_cache(4096)
def forms(kana):
    """`words`, and conjugated ones: 食べました for たべました."""
    out = list(words(kana))
    for ending, plain, kinds in conjugated():
        stem = kana[:-len(ending)]
        if not kana.endswith(ending) or not stem and plain != "くる":
            continue
        for cost, written, e in words(stem + plain):
            kind = {p for s in e["senses"] for p in s["pos"]}
            if kind & kinds and plain == "くる":
                out.append((cost + 1.5, ("来" + ending[1:]) if "来" in written else ending, e))
            elif kind & kinds and hiragana(written).endswith(plain):
                out.append((cost + 1.5, written[:-len(plain)] + ending, e))
    best = {}
    for cost, written, e in sorted(out, key=lambda w: w[0]):
        best.setdefault(written, (cost, written, e))
    return list(best.values())


def sentence(kana):
    """All of it, cut into the likeliest words."""
    best = [(0, "")] + [None] * len(kana)
    for i in range(len(kana)):
        before, text = best[i]
        ways = [(before + 16, i + 1, kana[i])]
        for end in range(i + 1, min(len(kana), i + LONGEST) + 1):
            piece = kana[i:end]
            if piece in SMALL:
                ways.append((before + (5 if len(piece) > 1 else 6), end, piece))
            elif piece[0] not in "っゃゅょぁぃぅぇぉんー" and (end == len(kana) or kana[end] not in "ゃゅょぁぃぅぇぉっー" or kana[end] == "っ"):
                found = forms(piece)
                if found:
                    ways.append((before + 8 + found[0][0] + (6 if len(piece) == 1 else 0), end, found[0][1]))
        for cost, end, written in ways:
            if best[end] is None or cost < best[end][0]:
                best[end] = (cost, text + written)
    return best[-1][1]


@functools.cache
def by_reading():
    out = {}
    for (data,) in dictionary.rows_of("SELECT data FROM kanji"):
        k = json.loads(data)
        if k["grade"]:
            for reading in k["on"] + k["kun"]:
                out.setdefault(hiragana(reading.strip("-").replace(".", "")), []).append((k["grade"], k["strokes"], k["literal"], ", ".join(k["meaning"][:2])))
                if "." in reading:
                    out.setdefault(hiragana(reading.strip("-").split(".")[0]), []).append((k["grade"] + 10, k["strokes"], k["literal"], ", ".join(k["meaning"][:2])))
    return {reading: sorted(set(found)) for reading, found in out.items()}


def candidates(text, limit=30):
    """[{text, read: how many of the kana it stands for, gloss,
    and for one word its id, word and kana in the dictionary: 食べる for 食べました}]"""
    kana = hiragana(text.strip())
    out = {}
    if not kana:
        return []

    def add(written, read, gloss="", word=None):
        if (written, read) not in out and len(out) < limit:
            out[written, read] = {"text": written, "read": read, "gloss": gloss} | (word or {})

    def add_word(found, read, most):
        for _, written, e in found[:most]:
            plain = written in e["kanji"] or written in e["kana"]
            add(written, read, "; ".join(e["senses"][0]["gloss"][:2]), {
                "id": e["id"], "word": written if plain else e["kanji"][0] if dictionary.is_kanji_form(written) else e["kana"][0],
                "kana": kana[:read] if plain else e["kana"][0]})
    if kana in SMALL:
        add(kana, len(kana))
    whole = forms(kana) if len(kana) <= LONGEST else []
    likely = [w for w in whole if w[0] < 6]
    add_word(likely, len(kana), 8)
    if not likely or len(kana) > 4:
        add(sentence(kana), len(kana))
    add(kana, len(kana))
    add("".join(chr(ord(c) + 96) if "ぁ" <= c <= "ゖ" else c for c in kana), len(kana))
    add_word(whole[len(likely):], len(kana), 6)
    if len(kana) > 1:
        for s in dictionary.suggest(kana, 6):
            add(s["word"], len(kana), s["gloss"], {k: s[k] for k in ("id", "word", "kana")})
    for _, _, literal, meaning in by_reading().get(kana, [])[:12]:
        add(literal, len(kana), meaning)
    # Only the beginning: the rest stays to be written.
    for size in range(min(len(kana) - 1, LONGEST), 0, -1):
        if kana[size] not in "ゃゅょぁぃぅぇぉっー":
            add_word([w for w in forms(kana[:size]) if w[0] < 6], size, 3 if size > 1 else 2)
    return list(out.values())
