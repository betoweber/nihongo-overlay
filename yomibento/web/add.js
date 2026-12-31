// Find a word in the dictionary, or write one yourself.
import { api, art, debounce, el, heading, ja, pair, speakButton, t, toast } from "./common.js";
import { kanaField } from "./kana-input.js";
import { senses } from "./entry.js";

let kept = ""; // the last search, for coming back to the page

export default async function add(box, app) {
  let turn = 0;
  const hint = t("Type a word to see its meanings, then save it.");
  const status = el("p", { class: "soft", role: "status" }, hint);
  const results = el("ul", { class: "results" });
  const note = el("div", { class: "found-note" }, art("thinking"), status);
  const say = (text, drawing) => { status.textContent = text; note.firstChild.src = `art/${drawing}.svg`; };
  const query = el("input", { type: "search", id: "dictionary", placeholder: t("neko, 猫 or cat"), value: kept, maxlength: 100 });
  const find = debounce(search, 280);
  query.addEventListener("input", find);

  function result(entry, first) {
    const word = entry.kanji[0] && !entry.senses[0].misc?.includes("uk") ? entry.kanji[0] : entry.kana[0];
    const button = entry.saved
      ? el("a", { class: "button saved", href: "#words/" + entry.id }, t("Saved. Open"))
      : el("button", { class: first ? "primary" : "", "aria-label": t("Save {word}", { word }), onclick: async () => {
        button.disabled = true;
        try {
          await api("words", { entry: entry.id });
          entry.saved = true;
          button.replaceWith(el("a", { class: "button saved just-saved", href: "#words/" + entry.id }, t("Saved. Open")));
          toast(t("Saved {word}", { word }));
          app.refresh();
        } catch (e) { button.disabled = false; toast(e.message); }
      } }, t("Save"));
    return el("li", {},
      el("div", { class: "result-word" }, ja(word, "headword"), entry.kana[0] !== word && ja(entry.kana[0], "soft"),
        speakButton(entry.kana[0], t("Listen")),
        entry.common ? el("span", { class: "tag" }, t("common")) : null),
      button, senses(entry, 4));
  }

  // `pick` is the id of a chosen suggestion: it goes first.
  async function search(pick) {
    const q = (kept = query.value.trim()), mine = ++turn;
    if (!q) { results.replaceChildren(); say(hint, "thinking"); return; }
    try {
      // A last n still waiting for its vowel is searched as ん.
      const [found, picked] = await Promise.all([
        api("search?" + new URLSearchParams({ q: q.replace(/([ぁ-ゖァ-ヺ])n$/, "$1ん") })),
        typeof pick === "number" ? api("entry/" + pick) : null]);
      if (mine !== turn) return;
      const entries = picked ? [{ ...picked, saved: !!picked.saved }, ...found.filter(e => e.id !== pick)] : found;
      results.replaceChildren(...entries.map((e, i) => result(e, i === 0)));
      say(entries.length ? "" : t("Nothing found. Check the spelling, or write the word yourself."), "face-think");
    } catch (e) { if (mine === turn) say(e.message, "oops"); }
  }

  const word = el("input", { name: "word", required: true, maxlength: 60 }), reading = el("input", { name: "kana", maxlength: 60 });
  const meaning = el("input", { name: "meaning", id: "own-meaning", required: true, maxlength: 500 });
  const fill = item => { word.value = item.word; reading.value = item.kana; meaning.value = item.gloss; meaning.focus(); };
  const own = el("form", { class: "own", onsubmit: async e => {
    e.preventDefault();
    try {
      const saved = await api("words", { word: word.value.trim(), kana: reading.value.trim(), meaning: meaning.value.trim() });
      own.reset();
      toast(t("Saved {word}", { word: saved.word }));
      app.refresh();
    } catch (x) { toast(x.message); }
  } },
    kanaField(word, { name: "word", label: pair("言葉", t("Word")), suggest: fill }),
    kanaField(reading, { name: "reading", label: pair("読み方", t("Reading in kana")), kanji: false }),
    el("label", { for: "own-meaning" }, t("Meaning")), meaning,
    el("button", { class: "primary" }, t("Add this word")));

  box.replaceChildren(heading("追加", t("Add a word")), el("div", { class: "add-page" },
    el("div", { class: "search" }, kanaField(query, { name: "search", label: t("Japanese, romaji or English"), mode: "en", suggest: item => { query.value = item.word; search(item.id); } })),
    el("div", { class: "found" }, note, results),
    el("details", { class: "write-own" }, el("summary", {}, t("Not in the dictionary? Write it yourself")), own)));
  if (kept) search();
  if (matchMedia("(pointer: fine)").matches) query.focus({ preventScroll: true });
}
