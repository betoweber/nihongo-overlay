// Japanese input for computers without it: romaji turns into kana while typing, and an
// on-screen keyboard that offers the kanji for the kana, like a phone's. Every Japanese field in the app uses this.
import { api, el, ja, memory, t } from "./common.js";

/* Conversion */

const TABLE = new Map();
const add = list => list.split(" ").forEach(pair => {
  const [, romaji, kana] = pair.match(/^([a-z'\-]+)(.+)$/);
  TABLE.set(romaji, kana);
});
add("aあ iい uう eえ oお kaか kiき kuく keけ koこ saさ siし shiし suす seせ soそ taた tiち chiち tuつ tsuつ teて toと naな niに nuぬ neね noの");
add("haは hiひ huふ fuふ heへ hoほ maま miみ muむ meめ moも yaや yuゆ yoよ raら riり ruる reれ roろ waわ wiうぃ weうぇ woを");
add("gaが giぎ guぐ geげ goご zaざ ziじ jiじ zuず zeぜ zoぞ daだ diぢ duづ deで doど baば biび buぶ beべ boぼ paぱ piぴ puぷ peぺ poぽ");
add("faふぁ fiふぃ feふぇ foふぉ fyuふゅ thiてぃ dhiでぃ twuとぅ dwuどぅ dhuでゅ thuてゅ whoうぉ yeいぇ shaしゃ shuしゅ sheしぇ shoしょ");
add("jaじゃ juじゅ jeじぇ joじょ chaちゃ chuちゅ cheちぇ choちょ tsaつぁ tsiつぃ tseつぇ tsoつぉ vaゔぁ viゔぃ vuゔ veゔぇ voゔぉ dzuづ djiぢ");
add("xaぁ xiぃ xuぅ xeぇ xoぉ laぁ liぃ luぅ leぇ loぉ xyaゃ xyuゅ xyoょ lyaゃ lyuゅ lyoょ xtuっ ltuっ xtsuっ ltsuっ xwaゎ -ー");
for (const [c, kana] of [["k", "き"], ["s", "し"], ["t", "ち"], ["c", "ち"], ["n", "に"], ["h", "ひ"], ["m", "み"], ["r", "り"],
  ["g", "ぎ"], ["z", "じ"], ["j", "じ"], ["d", "ぢ"], ["b", "び"], ["p", "ぴ"]])
  for (const [v, small] of [["a", "ゃ"], ["i", "ぃ"], ["u", "ゅ"], ["e", "ぇ"], ["o", "ょ"]]) TABLE.set(c + "y" + v, kana + small);
const PREFIXES = new Set([...TABLE.keys()].flatMap(k => Array.from({ length: k.length - 1 }, (_, i) => k.slice(0, i + 1))));
const MACRON = { ā: "aa", ī: "ii", ū: "uu", ē: "ei", ō: "ou" };

export const katakana = text => text.replace(/[ぁ-ゖ]/g, c => String.fromCharCode(c.charCodeAt(0) + 96));
export const hiragana = text => text.replace(/[ァ-ヶ]/g, c => String.fromCharCode(c.charCodeAt(0) - 96));

// Converts a run of romaji. `rest` is the unfinished tail; `ghost` says it ended in "nn", whose
// second n may still start the next syllable (konna). A capital letter gives katakana.
export function convert(run, { kata = false, final = false } = {}) {
  // ō is typed as ou, or as o and ー in katakana.
  run = run.replace(/[āīūēō]/gi, c => {
    const two = MACRON[c.toLowerCase()], long = kata || c !== c.toLowerCase() ? two[0] + "-" : two;
    return c === c.toLowerCase() ? long : long.toUpperCase();
  });
  const low = run.toLowerCase();
  let out = "", i = 0, ghost = false;
  const put = (kana, size) => {
    const capital = run[i] !== low[i];
    out += kata || capital ? katakana(kana) : kana;
    i += size;
  };
  while (i < low.length) {
    const c = low[i], next = low[i + 1];
    if (c === "n") {
      if (next === "'") { put("ん", 2); continue; }
      if (next === "n") {
        const more = low[i + 2];
        ghost = more === undefined && !final;
        put("ん", more && "aiueoy".includes(more) ? 1 : 2);
        continue;
      }
      if (next === undefined) { if (final) { put("ん", 1); continue; } break; }
      if (!"aiueoy".includes(next)) { put("ん", 1); continue; }
    }
    if ((c === next && "bcdfghjkmpqrstvwxz".includes(c)) || (c === "t" && next === "c")) { put("っ", 1); continue; }
    const size = [4, 3, 2, 1].find(n => i + n <= low.length && TABLE.has(low.slice(i, i + n)));
    if (size) { put(TABLE.get(low.slice(i, i + size)), size); continue; }
    if (!final && PREFIXES.has(low.slice(i))) break;
    out += run[i++];
  }
  return { kana: out, rest: run.slice(i), ghost };
}

// One keystroke: `before` is the text up to the caret, `ghost` the position after an "nn".
export function typed(before, ghost, kata = false) {
  let run = before.match(/[A-Za-z'\-āīūēōĀĪŪĒŌ]*$/)[0], head = before.slice(0, before.length - run.length);
  if (ghost === head.length && /^[aiueoy]/i.test(run)) run = (run[0] === run[0].toUpperCase() ? "N" : "n") + run;
  const { kana, rest, ghost: again } = convert(run, { kata });
  const text = head + kana + rest;
  return { text, ghost: again ? text.length : -1 };
}

/* Characters changed by the ゛ ゜ 小 keys */

const pairs = text => Object.fromEntries(text.split(" ").map(p => [p[0], p[1]]));
const MARKS = {
  "゛": pairs("かが きぎ くぐ けげ こご さざ しじ すず せぜ そぞ ただ ちぢ つづ てで とど はば ひび ふぶ へべ ほぼ うゔ"),
  "゜": pairs("はぱ ひぴ ふぷ へぺ ほぽ"),
  "小": pairs("あぁ いぃ うぅ えぇ おぉ つっ やゃ ゆゅ よょ わゎ"),
};
export function mark(char, kind) {
  const plain = hiragana(char);
  let base = plain;
  for (const table of Object.values(MARKS)) {
    const found = Object.keys(table).find(k => table[k] === plain);
    if (found) base = found;
  }
  const made = MARKS[kind][base];
  const result = !made ? null : made === plain ? base : made;
  return result && (plain === char ? result : katakana(result));
}

/* The field */

const HALVES = [["あいうえお", "かきくけこ", "さしすせそ", "たちつてと", "なにぬねの"], ["はひふへほ", "まみむめも", "や、ゆ。よ", "らりるれろ", "わ？を！ん"]];
let ids = 0;

function keyboardIcon() {
  const ns = "http://www.w3.org/2000/svg", svg = document.createElementNS(ns, "svg"), path = document.createElementNS(ns, "path");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("class", "icon");
  svg.setAttribute("aria-hidden", "true");
  path.setAttribute("d", "M3 6h18v12H3z M7 10h.01 M12 10h.01 M17 10h.01 M8 14h8");
  svg.append(path);
  return svg;
}

// Wraps an input. `name` keeps the learner's choice of あ/A and keyboard for that kind of field.
// `suggest(item)` is called when a dictionary suggestion is chosen; without it none are shown.
// `kanji: false` is for a reading: its keyboard writes kana only.
export function kanaField(input, { name, label, mode = "ja", suggest, kanji = true } = {}) {
  let kana = (memory.get("mode-" + name) || mode) === "ja", kata = false, open = memory.get("keyboard-" + name) === "1";
  let ghost = -1, composing = false, half = 0, items = [], active = -1, wait, asked = 0;
  let done = "", run = null;  // `done`: the text up to the last choice. `run`: the kana being turned into words, {text, start}.
  const id = "kana-" + ++ids;
  const list = el("ul", { class: "suggest", id, role: "listbox", "aria-label": t("Suggestions"), hidden: true });
  const keyboard = el("div", { class: "keyboard", role: "group", "aria-label": t("Japanese keyboard"), hidden: true });
  const choices = el("div", { class: "candidates", role: "group", "aria-label": t("Suggestions") });
  const keys = el("div", { class: "board" });
  if (kanji) keyboard.append(choices);
  keyboard.append(keys);
  const modeButton = (value, text, title) => el("button", { type: "button", title, "aria-label": title, onclick: () => setMode(value) }, el("span", { lang: "ja" }, text));
  const modes = [modeButton(true, "あ", t("Romaji turns into kana")), modeButton(false, "A", t("Type English or plain letters"))];
  const toggle = el("button", { type: "button", class: "kb-toggle", "aria-expanded": "false", "aria-label": t("Japanese keyboard"), title: t("Japanese keyboard"), onclick: () => show(!open) }, keyboardIcon(), ja("かな"));
  const hint = el("p", { class: "hint" });
  input.autocomplete = "off";
  input.setAttribute("autocapitalize", "off");
  input.spellcheck = false;
  if (suggest) Object.entries({ role: "combobox", "aria-controls": id, "aria-expanded": "false", "aria-autocomplete": "list" }).forEach(([k, v]) => input.setAttribute(k, v));

  function setMode(value) {
    kana = value;
    ghost = -1;
    memory.set("mode-" + name, value ? "ja" : "en");
    paint();
    input.focus({ preventScroll: true });
  }
  function paint() {
    modes.forEach((b, i) => b.setAttribute("aria-pressed", String(kana === !i)));
    input.lang = kana ? "ja" : "";
    hint.textContent = kana ? t("Romaji becomes kana (neko → ねこ). Hold Shift for katakana, type - for ー.") : "";
  }
  function show(value) {
    open = value;
    memory.set("keyboard-" + name, value ? "1" : "0");
    toggle.setAttribute("aria-expanded", String(value));
    keyboard.hidden = !value;
    // The phone's own keyboard would cover ours.
    input.inputMode = value && matchMedia("(pointer: coarse)").matches ? "none" : "text";
    close();
    if (value) { draw(); offer(); }
  }

  function insert(text, replace = 0) {
    const start = input.selectionStart ?? input.value.length, end = input.selectionEnd ?? start;
    const from = Math.max(0, start - replace);
    if (input.maxLength > 0 && input.value.length - (end - from) + text.length > input.maxLength) return;
    input.setRangeText(text, from, end, "end");
    // Suggestions follow the field, also when it was never tapped.
    if (!keyboard.contains(document.activeElement)) input.focus({ preventScroll: true });
    changed();
  }
  function changed() {
    input.dispatchEvent(new Event("input", { bubbles: true }));
  }
  function erase() {
    const start = input.selectionStart, end = input.selectionEnd;
    if (start === end && !start) return;
    input.setRangeText("", start === end ? start - 1 : start, end, "end");
    changed();
  }
  function modify(kind) {
    const at = input.selectionStart, made = at && mark(input.value[at - 1], kind);
    if (made) insert(made, 1);
  }
  const key = (text, action, props = {}) => el("button", { type: "button", tabindex: "0", ...props, onclick: action }, text);
  function draw() {
    const focused = [...keys.querySelectorAll("button")].indexOf(document.activeElement);
    const shape = c => kata ? katakana(c) : c;
    const grid = (rows, i) => el("div", { class: "keys" + (i === half ? " current" : "") }, rows.flatMap(row =>
      [...row].map(c => !"、。？！".includes(c) ? key(shape(c), () => insert(shape(c)), { lang: "ja" })
        : kanji ? key(c, () => insert(c), { lang: "ja", class: "mark" }) : el("span"))));
    keys.replaceChildren(
      el("div", { class: "halves" }, ["あ〜の", "は〜ん"].map((t, i) => key(t, () => { half = i; draw(); }, { lang: "ja", "aria-pressed": String(half === i) }))),
      el("div", { class: "grids" }, HALVES.map(grid)),
      el("div", { class: "functions" },
        key("゛", () => modify("゛"), { lang: "ja", "aria-label": t("Dakuten"), title: "か → が" }),
        key("゜", () => modify("゜"), { lang: "ja", "aria-label": t("Handakuten"), title: "は → ぱ" }),
        key("小", () => modify("小"), { lang: "ja", "aria-label": t("Small kana"), title: "つ → っ" }),
        key("ー", () => insert("ー"), { lang: "ja", "aria-label": t("Long vowel") }),
        key(kata ? "ひら" : "カタ", () => { kata = !kata; draw(); }, { lang: "ja", "aria-label": kata ? t("Switch to hiragana") : t("Switch to katakana") }),
        key(t("Space"), () => insert(" "), { class: "wide" }),
        key(t("Delete"), erase, { class: "wide" })));
    keys.querySelectorAll("button")[focused]?.focus();
  }
  // Keys must not take the focus away from the field.
  keyboard.addEventListener("pointerdown", e => e.preventDefault());

  function close() {
    list.hidden = true;
    active = -1;
    asked++;
    input.setAttribute("aria-expanded", "false");
    input.removeAttribute("aria-activedescendant");
  }
  function query() {
    const value = input.value.slice(0, input.selectionStart ?? undefined).trim();
    const written = value.match(/[ぁ-ゖァ-ヺー\u3400-\u9fff々]+(?=[a-z]{0,3}$)/i);
    if (written) return written[0];
    const { kana: whole } = convert(value, { final: true });
    return value.length > 1 && /^[ぁ-ゖァ-ヺー]+$/.test(whole) ? whole : "";
  }
  async function look() {
    const q = query(), turn = ++asked;
    if (!q) return close();
    const found = await api("suggest?limit=8&q=" + encodeURIComponent(q)).catch(() => []);
    if (turn !== asked || (document.activeElement !== input && !keyboard.contains(document.activeElement))) return;
    items = found;
    active = -1;
    if (!items.length) return close();
    list.replaceChildren(...items.map((item, i) => el("li", { id: `${id}-${i}`, role: "option", "aria-selected": "false", onclick: () => choose(i) },
      ja(item.word, "word"), item.kana !== item.word ? ja(item.kana, "soft") : el("span"), el("span", { class: "gloss" }, item.gloss))));
    list.hidden = false;
    input.setAttribute("aria-expanded", "true");
  }

  // The row above the keys: the kana before the caret, since the last choice, as words.
  async function offer() {
    if (!open || !kanji) return;
    const at = input.selectionStart ?? input.value.length, before = input.value.slice(0, at);
    if (!before.startsWith(done)) done = "";
    const kana = before.slice(done.length).match(/([ぁ-ゖァ-ヺー]+)([a-z]{0,3})$/i);
    const whole = !kana && suggest && !done ? query() : "";
    run = kana ? { text: kana[1].slice(-40), start: at - kana[2].length - Math.min(kana[1].length, 40) } : whole ? { text: whole, start: 0, length: at } : null;
    const turn = ++asked, mine = run;
    const found = run ? await api("convert?q=" + encodeURIComponent(run.text)).catch(() => []) : [];
    if (turn !== asked) return;
    choices.replaceChildren(...found.length ? found.map(item => el("button", { type: "button", class: "candidate", onclick: () => write(item, mine) },
      ja(item.text, "word"), el("span", { class: "gloss" }, item.gloss))) : [el("p", { class: "hint" }, t("Write in kana, then choose the word here."))]);
    choices.scrollLeft = 0;
  }
  function write(item, { text, start, length }) {
    const read = length || item.read;
    // The field moved on while the row was being filled.
    if (!length && input.value.slice(start, start + read) !== text.slice(0, read)) return offer();
    if (suggest && item.id && !start && read === input.value.length) {
      suggest(item);
      done = input.value;
      return offer();
    }
    const caret = (input.selectionStart ?? input.value.length) - read + item.text.length;
    if (input.maxLength > 0 && input.value.length - read + item.text.length > input.maxLength) return;
    input.setRangeText(item.text, start, start + read);
    input.setSelectionRange(caret, caret);
    done = input.value.slice(0, start + item.text.length);
    if (!keyboard.contains(document.activeElement)) input.focus({ preventScroll: true });
    changed();
  }
  choices.addEventListener("wheel", e => {
    if (e.deltaX || choices.scrollWidth <= choices.clientWidth) return;
    e.preventDefault();
    choices.scrollLeft += e.deltaY;
  }, { passive: false });
  function choose(i) {
    const item = items[i];
    close();
    suggest(item);
  }
  function move(step) {
    active = (active + step + items.length + (active < 0 && step < 0 ? 1 : 0)) % items.length;
    [...list.children].forEach((li, i) => li.setAttribute("aria-selected", String(i === active)));
    input.setAttribute("aria-activedescendant", `${id}-${active}`);
    list.children[active].scrollIntoView({ block: "nearest" });
  }
  list.addEventListener("pointerdown", e => e.preventDefault());

  function finish() {
    const at = input.selectionStart;
    if (kana && !composing && /n$/i.test(input.value.slice(0, at)) && !/[a-z]n$/i.test(input.value.slice(0, at))) {
      input.setRangeText(input.value[at - 1] === "N" ? "ン" : "ん", at - 1, at, "end");
      changed();
    }
  }
  input.addEventListener("compositionstart", () => { composing = true; close(); });
  input.addEventListener("compositionend", () => { composing = false; ghost = -1; changed(); });
  input.addEventListener("input", e => {
    if (composing || e.isComposing) return;
    if (kana && e.inputType === "insertText" && input.selectionStart === input.selectionEnd) {
      const at = input.selectionStart, before = input.value.slice(0, at);
      const made = typed(before, ghost === at - (e.data?.length || 1) ? ghost : -1, kata && open);
      if (made.text !== before) input.setRangeText(made.text, 0, at, "end");
      ghost = made.ghost;
    } else ghost = -1;
    clearTimeout(wait);
    if (open && kanji) wait = setTimeout(offer, 60);
    else if (suggest) wait = setTimeout(look, 120);
  });
  input.addEventListener("keydown", e => {
    if (composing || e.isComposing) return;
    if (!list.hidden && (e.key === "ArrowDown" || e.key === "ArrowUp")) { e.preventDefault(); move(e.key === "ArrowDown" ? 1 : -1); }
    else if (!list.hidden && e.key === "Escape") { e.preventDefault(); close(); }
    else if (e.key === "Enter") {
      finish();
      if (!list.hidden && active >= 0) { e.preventDefault(); choose(active); } else close();
      clearTimeout(wait);
    }
  });
  input.addEventListener("blur", () => { finish(); clearTimeout(wait); close(); });

  paint();
  if (!input.id) input.id = id + "-input";
  const field = el("div", { class: "kana-field" },
    label && el("label", { for: input.id }, label),
    el("div", { class: "field-row" }, el("div", { class: "field-box" }, input), el("div", { class: "segmented modes", role: "group", "aria-label": t("Typing") }, modes), toggle),
    el("div", { class: "suggest-anchor" }, list), hint, keyboard);
  show(open);
  return field;
}
