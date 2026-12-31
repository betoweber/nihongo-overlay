"""JMdict and KANJIDIC2 in one SQLite file. Works without any third-party package."""
import json
import re
import sqlite3
import sys
import threading
import zlib
from pathlib import Path

from .config import DICTIONARY
from .kana import from_romaji, hiragana, is_japanese

_connection, _tags, _opening, _asking = None, {}, threading.Lock(), threading.Lock()


# What build() writes. install.py makes a dictionary of an older form again.
FORM = "2"


def is_current(path=DICTIONARY):
    try:
        db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        try:
            return db.execute("SELECT value FROM meta WHERE key='form'").fetchone() == (FORM,)
        finally:
            db.close()
    except sqlite3.Error:
        return False


def build(jmdict, kanjidic, target=DICTIONARY):
    target = Path(target)
    target.unlink(missing_ok=True)
    db = sqlite3.connect(target)
    db.executescript("""
        CREATE TABLE entries(id INTEGER PRIMARY KEY, data BLOB);
        CREATE TABLE forms(text TEXT, entry INTEGER, common INTEGER);
        CREATE TABLE kanji(literal TEXT PRIMARY KEY, data TEXT);
        CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT);
        CREATE VIRTUAL TABLE glosses USING fts5(text, common UNINDEXED, content='', tokenize='porter');
    """)
    source = json.loads(Path(jmdict).read_text("utf-8"))
    tags = source["tags"]
    read_as = {k["text"]: word["kana"][0]["text"] for word in reversed(source["words"]) for k in word["kanji"] if word["kana"]}

    def short_for(sense):
        """猫 is also a wheelbarrow because it is short for 猫車: the full word and its reading."""
        full = next((r[0] for r in sense.get("related", []) if "abbr" in sense["misc"]), None)
        return [full, read_as.get(full, full)] if full else None
    for word in source["words"]:
        senses = []
        for s in word["sense"]:
            example = None
            for e in s.get("examples", [])[:1]:
                by = {x["lang"]: x["text"] for x in e["sentences"]}
                example = [by.get("jpn", ""), by.get("eng", "")]
            senses.append({
                "pos": s["partOfSpeech"], "gloss": [g["text"] for g in s["gloss"]],
                "misc": s["misc"], "info": s["info"], "example": example, "short_for": short_for(s),
            })
        kanji = [k["text"] for k in word["kanji"] if "sK" not in k["tags"]]
        kana = [k["text"] for k in word["kana"] if "sk" not in k["tags"]]
        common = any(k["common"] for k in word["kanji"] + word["kana"])
        entry = {"id": int(word["id"]), "kanji": kanji, "kana": kana, "common": common, "senses": senses}
        db.execute("INSERT INTO entries VALUES(?,?)", (entry["id"], zlib.compress(json.dumps(entry, ensure_ascii=False).encode())))
        texts = {(k["text"], k["common"]) for k in word["kanji"] + word["kana"]}
        texts |= {(hiragana(k["text"]), k["common"]) for k in word["kana"]}
        db.executemany("INSERT INTO forms VALUES(?,?,?)", [(t, entry["id"], int(c)) for t, c in texts])
        db.execute("INSERT INTO glosses(rowid, text, common) VALUES(?,?,?)",
                   (entry["id"], " ; ".join(g for s in senses for g in s["gloss"]), int(common)))
    for c in json.loads(Path(kanjidic).read_text("utf-8"))["characters"]:
        reading = c.get("readingMeaning") or {"groups": []}
        on, kun, meaning = [], [], []
        for g in reading["groups"]:
            on += [r["value"] for r in g["readings"] if r["type"] == "ja_on"]
            kun += [r["value"] for r in g["readings"] if r["type"] == "ja_kun"]
            meaning += [m["value"] for m in g["meanings"] if m["lang"] == "en"]
        misc = c["misc"]
        db.execute("INSERT OR REPLACE INTO kanji VALUES(?,?)", (c["literal"], json.dumps({
            "literal": c["literal"], "on": on, "kun": kun, "meaning": meaning,
            "strokes": misc["strokeCounts"][0], "jlpt": misc.get("jlptLevel"), "grade": misc.get("grade"),
        }, ensure_ascii=False)))
    db.execute("INSERT INTO meta VALUES('tags',?)", (json.dumps(tags),))
    db.execute("INSERT INTO meta VALUES('version',?)", (source["dictDate"],))
    db.execute("INSERT INTO meta VALUES('form',?)", (FORM,))
    db.execute("CREATE INDEX forms_text ON forms(text)")
    db.commit()
    db.execute("VACUUM")
    db.close()


def _db():
    """One read-only connection for all threads: a new one for every request made the server grow."""
    global _connection, _tags
    with _opening:
        if _connection is None:
            db = sqlite3.connect(f"file:{DICTIONARY}?mode=ro", uri=True, check_same_thread=False)
            _tags = json.loads(db.execute("SELECT value FROM meta WHERE key='tags'").fetchone()[0])
            _connection = db
    return _connection


def rows_of(sql, values=()):
    """All of an answer. One question at a time: two threads asking the same one at once fail with an InterfaceError."""
    db = _db()
    with _asking:
        return db.execute(sql, values).fetchall()


def entry(entry_id):
    row = next(iter(rows_of("SELECT data FROM entries WHERE id=?", (entry_id,))), None)
    if not row:
        return None
    e = json.loads(zlib.decompress(row[0]))
    for s in e["senses"]:
        s["pos_text"] = [_tags.get(p, p) for p in s["pos"]]
        s["misc_text"] = [_tags.get(m, m) for m in s["misc"]]
    return e


def exists(text):
    return rows_of("SELECT 1 FROM forms WHERE text=? LIMIT 1", (text,)) != []


def lookup(text, limit=6, prefer=lambda e: 0):
    ids = [r[0] for r in rows_of("SELECT DISTINCT entry FROM forms WHERE text=?", (text,))]
    found = [entry(i) for i in ids]

    def score(e):
        s = 8 * e["common"] + prefer(e)
        if e["kanji"][:1] == [text] or (not e["kanji"] and e["kana"][:1] == [text]):
            s += 6
        if not is_kanji_form(text) and any("uk" in x["misc"] for x in e["senses"][:1]):
            s += 6
        return s
    return sorted(found, key=score, reverse=True)[:limit]


def is_kanji_form(text):
    return bool(re.search(r"[\u3400-\u9fff々]", text))


def suggest(text, limit=8):
    """Words that begin with what is typed, for a keyboard that asks at every key: exact first, then common, then short."""
    kana = text.strip() if is_japanese(text) else from_romaji(text.strip())
    if not kana:
        return []
    rows = []
    for start in dict.fromkeys((kana, hiragana(kana))):
        rows += rows_of(
            "SELECT entry, text, common FROM forms WHERE text >= ? AND text < ? "
            "ORDER BY text != ?, common DESC, length(text), text, entry LIMIT ?", (start, start + "\uffff", start, limit * 6))
    starts = (kana, hiragana(kana))
    rows.sort(key=lambda r: (r[1] not in starts, not r[2], len(r[1])))
    out = {}
    for entry_id, form, _ in rows:
        if entry_id in out:
            continue
        e = entry(entry_id)
        reading = next((k for k in e["kana"] if hiragana(k).startswith(hiragana(form))), e["kana"][0])
        usually_kana = "uk" in e["senses"][0]["misc"]
        out[entry_id] = {"id": entry_id, "word": e["kanji"][0] if e["kanji"] and not usually_kana else reading, "kana": reading,
                         "gloss": "; ".join(e["senses"][0]["gloss"][:3])}
        if len(out) == limit:
            break
    return list(out.values())


def search(query, limit=20):
    """Japanese, romaji or English."""
    query = query.strip()
    if not query:
        return []
    ids = []

    def add(rows):
        ids.extend(r[0] for r in rows if r[0] not in ids)
    kana = query if is_japanese(query) else from_romaji(query)
    if kana:
        for text in dict.fromkeys((kana, hiragana(kana))):
            ids += [e["id"] for e in lookup(text, 10) if e["id"] not in ids]
    if not is_japanese(query):
        words = re.findall(r"[a-z0-9]+", query.lower())
        if words:
            rows = rows_of(
                "SELECT rowid FROM glosses WHERE glosses MATCH ? ORDER BY bm25(glosses) LIMIT 400",
                (" ".join(f'"{w}"' for w in words),))
            english = [entry(r[0]) for r in rows]

            def rank(e):
                glosses = [re.sub(r"^to |\s*\(.*?\)", "", g.lower()) for g in e["senses"][0]["gloss"]]
                exact = glosses.index(query.lower()) if query.lower() in glosses else 9
                grade = min([(kanji(c) or {}).get("grade") or 9 for c in "".join(e["kanji"][:1]) if is_kanji_form(c)] or [5])
                return exact == 9, not e["common"], exact > 1, not any(s["example"] for s in e["senses"]), grade
            english.sort(key=rank)
            english = [e["id"] for e in english if e["id"] not in ids]
            exact_kana = [i for i in ids if entry(i)["common"]]
            ids = exact_kana[:3] + english + [i for i in ids if i not in exact_kana[:3]]
    elif len(ids) < limit:
        add(rows_of("SELECT entry FROM forms WHERE text >= ? AND text < ? ORDER BY common DESC, length(text) LIMIT ?",
                    (kana, kana + "\uffff", limit * 2)))
    return [entry(i) for i in ids[:limit]]


def kanji(literal):
    row = next(iter(rows_of("SELECT data FROM kanji WHERE literal=?", (literal,))), None)
    return json.loads(row[0]) if row else None


if __name__ == "__main__":
    build(*sys.argv[1:])
