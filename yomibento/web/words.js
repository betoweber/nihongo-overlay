// The word list and one word in detail, side by side when there is room.
import { api, art, day, debounce, el, failed, heading, icon, iconButton, ja, memory, msg, onReach, origin, pair, plural, reconcile, remove, ruby, segmented, speakButton, t, toast, upTo } from "./common.js";
import { kanaField } from "./kana-input.js";
import { kanjiBlock, senses } from "./entry.js";

const PAGE = 60;
const keep = { q: "", show: "all" };
const path = id => "words/" + encodeURIComponent(id);
const isDue = w => !w.known && w.card && Date.parse(w.card.due) <= Date.now();

export default async function words(box, app, wanted) {
  let sort = memory.get("sort") || "new", total = 0, loaded = [], turn = 0, loading = false, selected = null, left = 0;
  const count = el("p", { class: "soft count", role: "status" });
  const list = el("ul", { class: "word-list" });
  const end = el("div", { class: "end" });
  const detail = el("section", { class: "detail", "aria-label": t("Word") });
  const query = el("input", { type: "search", "aria-label": t("Search your words"), placeholder: t("Search words"), value: keep.q });
  const search = debounce(() => { if (keep.q !== query.value.trim()) { keep.q = query.value.trim(); load(true); } });
  query.addEventListener("input", search);
  const sorter = el("select", { "aria-label": t("Sort"), onchange: e => { sort = e.target.value; memory.set("sort", sort); load(true); } },
    [["new", msg("Newest")], ["old", msg("Oldest")], ["due", msg("Due first")], ["kana", msg("By reading (あいうえお)")]].map(([v, text]) => el("option", { value: v, selected: v === sort }, t(text))));
  const browser = el("div", { class: "browser" },
    el("div", { class: "toolbar" },
      kanaField(query, { name: "search", mode: "en" }),
      el("div", { class: "filters" }, segmented(t("Show"), [["all", t("All")], ["learning", t("Learning")], ["known", t("Known")]], keep.show, v => { keep.show = v; load(true); }), sorter)),
    count, list, end);
  const layout = el("div", { class: "words-page" }, browser, detail);
  box.replaceChildren(heading("言葉", t("Words"), el("a", { class: "button round", href: "#add", "aria-label": t("Add a word"), title: t("Add a word") }, icon("add"))), layout);

  const params = () => ({ q: keep.q, show: keep.show, sort });
  async function load(fresh) {
    if (loading && !fresh) return;
    const mine = fresh ? ++turn : turn;
    loading = true;
    try {
      const answer = await api("words?" + new URLSearchParams({ ...params(), limit: PAGE, offset: fresh ? 0 : loaded.length }));
      if (mine !== turn) return;
      const have = new Set(fresh ? [] : loaded.map(w => w.id));
      put([...(fresh ? [] : loaded), ...answer.words.filter(w => !have.has(w.id))], answer.total);
    } catch (e) { if (fresh) list.replaceChildren(failed(e.message, () => load(true))); else toast(e.message); } finally { if (mine === turn) loading = false; }
  }
  // Fetch again what is shown, after a change here or elsewhere. The open word is left alone.
  async function refresh() {
    const mine = turn;
    const answer = await upTo("words", params(), "words", Math.max(PAGE, loaded.length));
    if (mine === turn) put(answer.rows, answer.total);
  }
  function put(rows, all) {
    const old = new Map(loaded.map(w => [w.id, w]));
    loaded = rows.map(w => old.has(w.id) ? Object.assign(old.get(w.id), w) : w);
    total = all;
    end.hidden = !loaded.length || loaded.length >= total;
    count.textContent = total ? plural(total, "{n} word", "{n} words") : "";
    reconcile(list, loaded, row);
    list.querySelector(`[data-id="${CSS.escape(selected || "")}"] button`)?.setAttribute("aria-current", "true");
    if (!total) list.replaceChildren(el("li", { class: "empty nothing" }, art(keep.q || keep.show !== "all" ? "face-think" : "words-empty"), keep.q || keep.show !== "all"
      ? el("p", {}, t("No words match. Change the search or show all."))
      : el("p", {}, t("Words you save while playing, or add yourself, are kept here."), " ", el("a", { href: "#add" }, t("Add your first word")), ".")));
  }
  function row(w) {
    return el("li", {}, el("button", { class: "word-row", "aria-current": w.id === selected ? "true" : false, onclick: () => open(w, true) },
      el("span", { class: "w" }, ja(w.word, "headword"), w.kana !== w.word && ja(w.kana, "soft")),
      el("span", { class: "m" }, w.meaning),
      el("span", { class: "s" + (w.known ? " known" : "") }, w.known ? t("Known") : isDue(w) ? t("Due") : "")));
  }
  function close() {
    selected = null;
    layout.classList.remove("open");
    detail.replaceChildren(el("div", { class: "soft placeholder" }, art("lunch-box", "ornament"), el("p", {}, t("Pick a word to see all its meanings, its kanji and where you met it."))));
    list.querySelector("[aria-current]")?.removeAttribute("aria-current");
    history.replaceState(null, "", "#words");
    scrollTo(0, left);
  }

  async function open(w, focus) {
    if (!selected) left = scrollY;
    selected = w.id;
    list.querySelector("[aria-current]")?.removeAttribute("aria-current");
    list.querySelector(`[data-id="${CSS.escape(w.id)}"] button`)?.setAttribute("aria-current", "true");
    layout.classList.add("open");
    history.replaceState(null, "", "#words/" + encodeURIComponent(w.id));
    const dictionary = el("div", { class: "dictionary" });
    detail.replaceChildren(...view(w, dictionary));
    detail.scrollTop = 0;
    if (!matchMedia("(min-width: 1080px)").matches) scrollTo(0, 0);
    if (focus) detail.querySelector("h2").focus({ preventScroll: true });
    if (!w.entry) return;
    try {
      const entry = await api("entry/" + w.entry);
      if (selected !== w.id) return;
      const spellings = [...entry.kanji, ...entry.kana].filter(s => s !== w.word && s !== w.kana);
      dictionary.replaceChildren(el("h3", {}, pair("辞書", t("Dictionary"))), senses(entry, Infinity, true),
        spellings.length ? el("p", { class: "soft" }, t("Also written"), " ", ja(spellings.join("、"))) : "",
        ...kanjiBlock(entry.kanji_info));
    } catch (e) { dictionary.replaceChildren(el("p", { class: "error" }, e.message)); }
  }

  async function change(w, body) {
    try { Object.assign(w, await api(path(w.id), body, "PATCH")); await refresh(); return true; } catch (e) { toast(e.message); return false; }
  }

  function view(w, dictionary) {
    const note = el("textarea", { id: "note", rows: 2, maxlength: 2000, placeholder: t("A memory hook, where you saw it…"), onchange: async e => { if (await change(w, { note: e.target.value })) toast(t("Note saved")); } });
    note.value = w.note || "";
    return [
      iconButton("back", t("All words"), { class: "back", onclick: close }),
      el("div", { class: "word-head" },
        el("div", { class: "word-head-row" }, el("h2", { tabindex: -1 }, ruby(w.word, w.kana, "headword" + (w.word.length > 8 ? " long" : ""))), speakButton(w.kana || w.word, t("Listen"))),
        app.romaji() && w.romaji ? el("p", { class: "romaji" }, w.romaji) : "",
        el("p", { class: "meaning" + (w.meaning.length > 120 ? " long" : "") }, w.meaning)),
      el("div", { class: "actions" },
        el("button", { "aria-pressed": String(!!w.known), title: t("Known words are not reviewed"), onclick: async () => { if (await change(w, { known: !w.known })) { open(w); app.refresh(); } } }, w.known ? t("Learn again") : t("I know this")),
        iconButton("edit", t("Edit"), { onclick: () => edit(w) }),
        iconButton("remove", t("Remove"), { class: "danger", onclick: () => drop(w) })),
      w.sentence ? el("figure", { class: "met" }, el("h3", {}, t("Where you met it")), el("blockquote", { lang: "ja" }, w.sentence),
        w.translation ? el("p", {}, w.translation) : "", el("figcaption", { class: "soft" }, origin(w))) : "",
      el("label", { class: "note-field", for: "note" }, el("h3", {}, pair("メモ", t("Your note")))), note,
      dictionary,
      w.added ? el("p", { class: "soft added" }, [t("Added {date}", { date: day(w.added) }),
        !w.known && w.card?.due && (isDue(w) ? t("next review now") : t("next review {date}", { date: day(w.card.due) }))].filter(Boolean).join(" · ")) : "",
    ];
  }

  function edit(w) {
    const reading = el("input", { name: "kana", maxlength: 60, value: w.kana });
    const meaning = el("textarea", { name: "meaning", id: "edit-meaning", rows: 3, maxlength: 500, required: true });
    meaning.value = w.meaning;
    const form = el("form", { class: "edit", onsubmit: async e => {
      e.preventDefault();
      if (await change(w, { kana: reading.value.trim(), meaning: meaning.value.trim() })) open(w, true);
    } },
      kanaField(reading, { name: "reading", label: t("Reading"), kanji: false }),
      el("label", { for: "edit-meaning" }, t("Meaning")), meaning,
      el("div", { class: "actions" }, el("button", { class: "primary" }, t("Save changes")), el("button", { type: "button", onclick: () => open(w, true) }, t("Cancel"))));
    detail.querySelector(".word-head").after(form);
    detail.querySelector(".actions:not(form .actions)").hidden = true;
    meaning.focus();
  }

  function drop(w) {
    close();
    remove(path(w.id), t("Removed {word}", { word: w.word }), refresh);
  }

  close();
  const stop = onReach(end, () => !end.hidden && load());
  await load(true);
  if (wanted) {
    // The word may be further down than the first page.
    const w = loaded.find(x => x.id === wanted) || (/^\d+$/.test(wanted)
      ? (await api("entry/" + wanted).catch(() => ({}))).saved
      : (await api("words?" + new URLSearchParams({ q: wanted.replace(/^own:/, "") }))).words.find(x => x.id === wanted));
    if (w) open(w);
  }
  return {
    leave: stop,
    refresh,
    keys: e => { if (e.key === "Escape" && selected && !e.target.closest("input, textarea")) close(); },
  };
}
