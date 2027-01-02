"""Exchange rows with the online copy. Both sides keep the newest version of each row, and of
the theme, the language and the level."""
import base64
import json
import threading
import urllib.error
import urllib.parse
import urllib.request

from . import before, config, update

_lock = threading.Lock()


def _call(url, password, body):
    request = urllib.request.Request(url.rstrip("/") + "/api/sync", json.dumps(body, ensure_ascii=False).encode(), {
        "Content-Type": "application/json", "Authorization": "Basic " + base64.b64encode(f":{password}".encode()).decode(), "User-Agent": "ukiwa"} | before.HEADERS)
    with urllib.request.urlopen(request, timeout=20, context=config.trust()) as answer:
        return json.load(answer)


def run(store):
    settings = config.load()
    url, password = settings["sync_url"], settings["sync_password"]
    if not url:
        return {"on": False}
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != "https" and (parts.scheme, parts.hostname) not in (("http", "127.0.0.1"), ("http", "localhost")):
        return {"on": True, "error": "The address must start with https://"}
    with _lock:
        if store.state("remote") != url:
            store.state("remote", url)
            store.state("pushed", 0)
            store.state("pulled", 0)
        try:
            while True:
                rows, pulled = store.changes(int(store.state("pushed") or 0)), int(store.state("pulled") or 0)
                answer = _call(url, password, {"rows": rows, "since": pulled, "choices": config.choices(), "version": update.VERSION})
                # Another database at the same address, or an older copy of it: begin again.
                known, there = store.state("remote_id"), answer["id"]
                store.state("remote_id", there)
                if (known and known != there) or answer["last"] < pulled:
                    store.state("pushed", 0)
                    store.state("pulled", 0)
                    continue
                if rows:
                    store.state("pushed", rows[-1]["seq"])
                store.merge(answer["rows"])
                config.take(answer.get("choices"))  # an older server has none
                if answer["rows"]:
                    store.state("pulled", answer["rows"][-1]["seq"])
                if not rows and not answer["rows"]:
                    theirs = str(answer.get("version", ""))  # one from before 0.2.2 does not say it, and stays as it is
                    return {"on": True, "error": "", "version": theirs, "update": str(answer.get("update", "")) if theirs else "rebuild"}
        except urllib.error.HTTPError as e:
            return {"on": True, "error": "Wrong password" if e.code in (401, 403) else "Too many wrong passwords. Trying again soon" if e.code == 429 else f"The server answered {e.code}"}
        except (OSError, ValueError, KeyError):
            return {"on": True, "error": "The online copy did not answer"}
