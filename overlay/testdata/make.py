"""Writes the lines the fake worker answers with. Run after changing them."""
import json, pathlib


def sense(pos, gloss, misc=(), info=(), example=None):
    return {"pos_text": list(pos), "misc_text": list(misc), "gloss": list(gloss), "info": list(info), "example": example}


def entry(i, kanji, kana, senses, common=True):
    return {"id": i, "kanji": kanji, "kana": kana, "common": common, "senses": senses}


def kanji(literal, on, kun, meaning, strokes, jlpt=None, grade=None):
    return {"literal": literal, "on": on, "kun": kun, "meaning": meaning, "strokes": strokes, "jlpt": jlpt, "grade": grade}


def word(surface, kana, romaji, base="", type="名詞", note="", parts=(), entries=(), kanji=()):
    return {"surface": surface, "kana": kana, "romaji": romaji, "base": base or surface, "type": type, "note": note,
            "parts": list(parts), "entries": list(entries), "kanji": list(kanji)}


def p(surface):
    return {"surface": surface, "plain": True}


YUUSHA = word("勇者", "ゆうしゃ", "yuusha", entries=[entry(1539410, ["勇者"], ["ゆうしゃ", "ゆうじゃ"], [
    sense(["noun (common)"], ["hero", "brave person"]),
    sense(["noun (common)"], ["Hero (of a role-playing game)"], info=["esp. in fantasy games"])])],
    kanji=[kanji("勇", ["ユウ"], ["いさ.む"], ["courage", "cheer up", "be in high spirits", "bravery"], 9, 1, 8),
           kanji("者", ["シャ"], ["もの"], ["someone", "person"], 8, 2, 3)])
YO = word("よ", "", "yo", type="助詞", note="Used to call out to someone or to stress a point.")
KONO = word("この", "", "kono", type="連体詞", entries=[entry(1582920, ["此の"], ["この"], [
    sense(["pre-noun adjectival"], ["this"], misc=["word usually written using kana alone"])])])
MURA = word("村", "むら", "mura", entries=[entry(1381880, ["村"], ["むら"], [
    sense(["noun (common)"], ["village"], example=["村は静かだった。", "The village was quiet."])])],
    kanji=[kanji("村", ["ソン"], ["むら"], ["village", "town"], 7, 2, 1)])
WO = word("を", "", "o", type="助詞", note="Marks what the action is done to.")
SUKUTTE = word("救って", "すくって", "sukutte", base="救う", type="動詞", parts=[{"text": "て", "note": "joins it to くれる: do it for me"}], entries=[
    entry(1229350, ["救う", "済う"], ["すくう"], [
        sense(["Godan verb with 'u' ending", "transitive verb"], ["to rescue from", "to help out of", "to save"], example=["彼は子供を救った。", "He saved the child."]),
        sense(["Godan verb with 'u' ending", "transitive verb"], ["to lead to salvation"], info=["in religion"]),
        sense(["Godan verb with 'u' ending", "transitive verb"], ["to reform", "to set right"]),
        sense(["Godan verb with 'u' ending", "transitive verb"], ["to redeem (a situation)"])]),
    entry(1596140, ["掬う"], ["すくう"], [sense(["Godan verb with 'u' ending", "transitive verb"], ["to scoop", "to ladle out"])])],
    kanji=[kanji("救", ["キュウ"], ["すく.う"], ["salvation", "save", "help", "rescue", "reclaim"], 11, 1, 4)])
KURE = word("くれないか", "", "kurenai ka", base="くれる", type="動詞", note="A request: won't you … for me?", entries=[entry(1269130, ["呉れる"], ["くれる"], [
    sense(["Ichidan verb - kureru special class"], ["to give", "to let (one) have"], misc=["word usually written using kana alone"]),
    sense(["auxiliary verb", "Ichidan verb - kureru special class"], ["to do for one", "to take the trouble to do"], info=["after the -te form of a verb"])])])

SHORT = [YUUSHA, YO, p("、"), KONO, MURA, WO, SUKUTTE, KURE, p("。")]
LONG = SHORT + [p("「"), YUUSHA, p("」"), YO, p("、"), KONO, MURA, WO, SUKUTTE, KURE, p("。"), p(" HP 120 / MP 45 "), KONO, MURA, WO, SUKUTTE, KURE, p("……"), YUUSHA, YO, p("、"), KONO, MURA, WO, SUKUTTE, KURE, p("。")]


def line(words):
    return {"text": "".join(w["surface"] for w in words), "words": words}


here = pathlib.Path(__file__).parent
for name, data in [
    ("short", line(SHORT)),
    ("long", line(LONG)),
]:
    (here / f"{name}.json").write_text(json.dumps(data, ensure_ascii=False) + "\n", encoding="utf-8")
