"""The learner's own database: words, sentences, reviews and kana practice.

Every row is {kind, id, updated, deleted, data}. The newest version of a row wins, which lets
the computer and the online copy exchange rows in any order.
"""
import json
import sqlite3
import threading
import time
import uuid
from datetime import datetime, timedelta, timezone

KINDS = {"word", "sentence", "review", "kana"}


class Store:
    def __init__(self, path):
        self.lock = threading.RLock()
        self.words_changed = True  # saved.txt has to be looked at again
        self.arrived = False  # rows came from the other side
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.executescript("""
            PRAGMA journal_mode=WAL;
            CREATE TABLE IF NOT EXISTS items(
                kind TEXT, id TEXT, updated REAL, deleted INTEGER, data TEXT, seq INTEGER, PRIMARY KEY(kind, id));
            CREATE INDEX IF NOT EXISTS items_seq ON items(seq);
            CREATE TABLE IF NOT EXISTS state(key TEXT PRIMARY KEY, value TEXT);
        """)
        if not self.state("id"):
            self.state("id", uuid.uuid4().hex)

    def close(self):
        with self.lock:
            self.db.close()

    def _seq(self):
        return self.db.execute("SELECT COALESCE(MAX(seq), 0) + 1 FROM items").fetchone()[0]

    def put(self, kind, item_id, data, deleted=False, updated=None):
        with self.lock, self.db:
            self.db.execute("INSERT OR REPLACE INTO items VALUES(?,?,?,?,?,?)",
                            (kind, item_id, updated or time.time(), int(deleted), json.dumps(data, ensure_ascii=False), self._seq()))
            self.words_changed |= kind == "word"
        return {"id": item_id, **data}

    def get(self, kind, item_id):
        with self.lock:
            row = self.db.execute("SELECT data FROM items WHERE kind=? AND id=? AND deleted=0", (kind, item_id)).fetchone()
        return {"id": item_id, **json.loads(row[0])} if row else None

    def removed(self, kind, item_id):
        """(when, data) of a deleted row, or None."""
        with self.lock:
            row = self.db.execute("SELECT updated, data FROM items WHERE kind=? AND id=? AND deleted=1", (kind, item_id)).fetchone()
        return (row[0], json.loads(row[1])) if row else None

    def all(self, kind):
        with self.lock:
            rows = self.db.execute("SELECT id, data FROM items WHERE kind=? AND deleted=0", (kind,)).fetchall()
        return [{"id": i, **json.loads(d)} for i, d in rows]

    def update(self, kind, item_id, changes):
        with self.lock:
            item = self.get(kind, item_id)
            if not item:
                raise KeyError(item_id)
            item.update(changes)
            item.pop("id")
            return self.put(kind, item_id, item)

    def delete(self, kind, item_id):
        with self.lock:
            item = self.get(kind, item_id)
            if item:
                item.pop("id")
                self.put(kind, item_id, item, deleted=True)

    def restore(self, kind, item_id):
        """Bring a removed row back, as a change like any other. None if it is not a removed one."""
        with self.lock:
            removed = self.removed(kind, item_id)
            return self.put(kind, item_id, removed[1]) if removed else None

    # Sync

    def state(self, key, value=None):
        with self.lock, self.db:
            if value is not None:
                self.db.execute("INSERT OR REPLACE INTO state VALUES(?,?)", (key, str(value)))
            row = self.db.execute("SELECT value FROM state WHERE key=?", (key,)).fetchone()
        return row[0] if row else ""

    def changes(self, since, limit=500):
        with self.lock:
            rows = self.db.execute("SELECT kind,id,updated,deleted,data,seq FROM items WHERE seq>? ORDER BY seq LIMIT ?", (since, limit)).fetchall()
        size = 0
        for i, row in enumerate(rows):  # at most about 1.5 million letters at once, the server takes no more than 8 MB
            size += len(row[4])
            if i and size > 1_500_000:
                rows = rows[:i]
                break
        return [dict(zip(("kind", "id", "updated", "deleted", "data", "seq"), r)) for r in rows]

    def last(self):
        with self.lock:
            return self._seq() - 1

    def merge(self, rows):
        applied = 0
        with self.lock, self.db:
            for r in rows:
                if r["kind"] not in KINDS or not isinstance(json.loads(r["data"]), dict):
                    raise ValueError("unknown row")
                old = self.db.execute("SELECT updated FROM items WHERE kind=? AND id=?", (r["kind"], r["id"])).fetchone()
                if old and old[0] >= float(r["updated"]):
                    continue
                self.db.execute("INSERT OR REPLACE INTO items VALUES(?,?,?,?,?,?)",
                                (r["kind"], str(r["id"]), float(r["updated"]), int(r["deleted"]), r["data"], self._seq()))
                applied += 1
                self.words_changed |= r["kind"] == "word"
            self.arrived |= applied > 0
        return applied

    def add_backup(self, data):
        """Rows of a backup (the "json" export) that are not here. Nothing here is replaced. Returns how many were added."""
        from fsrs import Card
        good, now = [], time.time()
        for kind in KINDS:
            for row in data.get(kind) or []:
                row = dict(row)
                item_id = row.pop("id")
                texts = {"word": ("word", "kana", "meaning", "note", "sentence", "translation"), "review": ("word",), "kana": (),
                         "sentence": ("text", "translation")}[kind]
                if not isinstance(item_id, str) or not all(isinstance(row[k], str) for k in texts):
                    raise ValueError(kind)
                if kind == "word":
                    Card.from_dict(row["card"])
                    row["known"] = row["known"] is True
                    if not isinstance(row["entry"], int | None):
                        raise ValueError("entry")
                if kind == "kana":
                    row |= {k: int(row[k]) for k in ("right", "wrong", "streak")}
                if kind == "sentence":
                    row["at"] = float(row["at"])
                else:
                    _time(row["added" if kind == "word" else "at"]).astimezone()
                good.append((kind, item_id, row))
        with self.lock:
            missing = [(kind, item_id, row) for kind, item_id, row in good if not self.get(kind, item_id)]
            for kind, item_id, row in missing:
                self.put(kind, item_id, row, updated=now)
        return len(missing)

    # Study

    def save_word(self, word, kana, meaning, entry=None, **extra):
        item_id = str(entry) if entry else "own:" + word
        with self.lock:
            old = self.get("word", item_id)
            if old:
                return old
            from fsrs import Card
            return self.put("word", item_id, {
                "word": word, "kana": kana, "meaning": meaning, "entry": entry, "note": extra.get("note", ""),
                "sentence": extra.get("sentence", ""), "translation": extra.get("translation", ""),
                "known": False, "added": extra.get("added") or _now().isoformat(), "card": Card().to_dict(),
            })

    def due(self, words=None):
        now = _now()
        words = self.all("word") if words is None else words
        return sorted((w for w in words if not w["known"] and _time(w["card"]["due"]) <= now), key=lambda w: w["card"]["due"])

    def review(self, item_id, grade):
        from fsrs import Card, Rating, Scheduler
        with self.lock:
            word = self.get("word", item_id)
            if not word:
                raise KeyError(item_id)
            card, _ = Scheduler().review_card(Card.from_dict(word["card"]), Rating(grade))
            review = uuid.uuid4().hex
            self.put("review", review, {"word": item_id, "grade": grade, "at": _now().isoformat(), "before": word["card"]})
            self.state("last_review", review)
            return self.update("word", item_id, {"card": card.to_dict()})

    def preview(self, word):
        """When the word would come back after each grade, 1 to 4."""
        from fsrs import Card, Rating, Scheduler
        scheduler, card = Scheduler(), Card.from_dict(word["card"])
        return [scheduler.review_card(card, Rating(grade))[0].due.isoformat() for grade in (1, 2, 3, 4)]

    def undo(self, item_id=None):
        """Take back the last grade given here. The word as it was, or None if there is nothing to undo or it was about another word."""
        with self.lock:
            review = self.get("review", self.state("last_review"))
            if not review or item_id not in (None, review["word"]) or not self.get("word", review["word"]):
                return None
            self.delete("review", review["id"])
            self.state("last_review", "")
            return self.update("word", review["word"], {"card": review["before"]})

    def kana_answer(self, char, right):
        with self.lock:
            old = self.get("kana", char) or {"right": 0, "wrong": 0, "streak": 0}
            old.pop("id", None)
            old["right" if right else "wrong"] += 1
            old["streak"] = old["streak"] + 1 if right else 0
            return self.put("kana", char, old | {"at": _now().isoformat()})

    def progress(self):
        words, reviews, kana = self.all("word"), self.all("review"), self.all("kana")
        days = {_time(x).astimezone().date() for x in
                [w["added"] for w in words] + [r["at"] for r in reviews] + [k["at"] for k in kana]}
        today = datetime.now().date()
        day = today if today in days else today - timedelta(days=1)
        streak = 0
        while day in days:
            streak, day = streak + 1, day - timedelta(days=1)
        return {
            "words": len(words), "known": sum(w["known"] for w in words), "due": len(self.due(words)),
            "strong": sum((w["card"].get("stability") or 0) >= 21 for w in words),
            "kana": sum(k["streak"] >= 3 for k in kana), "sentences": len(self.all("sentence")),
            "reviews": len(reviews), "streak": streak,
        }


def _now():
    return datetime.now(timezone.utc)


def _time(text):
    return datetime.fromisoformat(text)
