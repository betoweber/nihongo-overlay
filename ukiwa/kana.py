"""Kana conversion. Romaji keeps the kana spelling (とう = tou), so it can be typed back."""
import re

_H = {
    "あ": "a", "い": "i", "う": "u", "え": "e", "お": "o", "か": "ka", "き": "ki", "く": "ku", "け": "ke", "こ": "ko",
    "さ": "sa", "し": "shi", "す": "su", "せ": "se", "そ": "so", "た": "ta", "ち": "chi", "つ": "tsu", "て": "te", "と": "to",
    "な": "na", "に": "ni", "ぬ": "nu", "ね": "ne", "の": "no", "は": "ha", "ひ": "hi", "ふ": "fu", "へ": "he", "ほ": "ho",
    "ま": "ma", "み": "mi", "む": "mu", "め": "me", "も": "mo", "や": "ya", "ゆ": "yu", "よ": "yo",
    "ら": "ra", "り": "ri", "る": "ru", "れ": "re", "ろ": "ro", "わ": "wa", "ゐ": "i", "ゑ": "e", "を": "o", "ん": "n",
    "が": "ga", "ぎ": "gi", "ぐ": "gu", "げ": "ge", "ご": "go", "ざ": "za", "じ": "ji", "ず": "zu", "ぜ": "ze", "ぞ": "zo",
    "だ": "da", "ぢ": "ji", "づ": "zu", "で": "de", "ど": "do", "ば": "ba", "び": "bi", "ぶ": "bu", "べ": "be", "ぼ": "bo",
    "ぱ": "pa", "ぴ": "pi", "ぷ": "pu", "ぺ": "pe", "ぽ": "po", "ゔ": "vu",
    "ぁ": "a", "ぃ": "i", "ぅ": "u", "ぇ": "e", "ぉ": "o", "ゃ": "ya", "ゅ": "yu", "ょ": "yo", "ゎ": "wa",
}
_PAIRS = {
    "ふぁ": "fa", "ふぃ": "fi", "ふぇ": "fe", "ふぉ": "fo", "てぃ": "ti", "でぃ": "di", "とぅ": "tu", "どぅ": "du",
    "でゅ": "dyu", "うぃ": "wi", "うぇ": "we", "うぉ": "wo", "ゔぁ": "va", "ゔぃ": "vi", "ゔぇ": "ve", "ゔぉ": "vo",
    "しぇ": "she", "じぇ": "je", "ちぇ": "che", "つぁ": "tsa", "つぇ": "tse", "つぉ": "tso",
}
for _k, _r in list(_H.items()):
    if _r.endswith("i") and len(_r) > 1:
        for _s, _v in zip("ゃゅょ", "auo"):
            _stem = _r[:-1]
            _PAIRS[_k + _s] = _stem + (_v if _stem in ("sh", "ch", "j") else "y" + _v)


def hiragana(text):
    return "".join(chr(ord(c) - 96) if "ァ" <= c <= "ヶ" else c for c in text)


def romaji(text):
    text, out, i, double = hiragana(text), "", 0, False
    while i < len(text):
        pair, c = text[i:i + 2], text[i]
        if c == "っ":
            double, i = True, i + 1
            continue
        if c == "ー":
            out += out[-1] if out and out[-1] in "aiueo" else "-"
            i += 1
            continue
        if pair in _PAIRS:
            r, i = _PAIRS[pair], i + 2
        else:
            r, i = _H.get(c, c), i + 1
            if c == "ん" and i < len(text) and _H.get(text[i], "")[:1] in tuple("aiueoy"):
                r = "n'"
        if double and r[0].isalpha() and r[0] not in "aiueo":
            r = ("t" if r.startswith("ch") else r[0]) + r
        double = False
        out += r
    return out


_BACK = {}
for _table in (_H, _PAIRS):
    for _k, _r in _table.items():
        if _k not in "ぁぃぅぇぉゃゅょゎゐゑぢづを":
            _BACK.setdefault(_r, _k)
_BACK |= {"si": "し", "ti": "ち", "tu": "つ", "hu": "ふ", "zi": "じ", "wo": "を", "nn": "ん", "n'": "ん", "di": "ぢ", "du": "づ",
          "sya": "しゃ", "syu": "しゅ", "syo": "しょ", "tya": "ちゃ", "tyu": "ちゅ", "tyo": "ちょ",
          "zya": "じゃ", "zyu": "じゅ", "zyo": "じょ", "-": "ー"}


def from_romaji(text):
    """Hiragana for typed romaji, or '' if it is not romaji."""
    text, out, i = text.lower().replace(" ", ""), "", 0
    while i < len(text):
        if i + 1 < len(text) and text[i] == text[i + 1] and text[i] not in "aiueon" or text[i:i + 2] == "tc":
            out, i = out + "っ", i + 1
            continue
        for size in (3, 2, 1):
            chunk = text[i:i + size]
            if len(chunk) == size and chunk in _BACK and not (chunk == "nn" and text[i + 2:i + 3] in tuple("aiueoy")):
                out, i = out + _BACK[chunk], i + size
                break
        else:
            return ""
    return out


def has_kanji(text):
    return bool(re.search(r"[\u3400-\u9fff々〆]", text))


def is_japanese(text):
    return bool(re.search(r"[ぁ-ゖァ-ヺ\u3400-\u9fff]", text))
