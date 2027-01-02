// Dictionary entries and kanji, as shown in word details and search results.
import { el, ja, pair, plural, pronounce, ruby, speakButton, t } from "./common.js";

// A part of speech or a note of the dictionary. The table has it short already; English is shortened here.
const short = text => t(text) === text ? text.replace(" (common) (futsuumeishi)", "").replace(/ \(keiyoushi\)| \(keiyodoshi\)/, "") : t(text);

const RARE = ["abbr", "arch", "obs", "dated", "rare", "hist", "sl", "net-sl", "vulg", "derog", "poet", "joc"];
// 猫 is a cat, and in the dictionary also a geisha. It does not say which meanings are unusual, but
// it has example sentences for those in real use: these stay in sight and the others wait behind a button.
// An abbreviation shows the full word, which explains it, so it stays too.
const usual = (s, i) => !i || s.short_for || (s.example?.length && !s.misc?.some(m => RARE.includes(m)));

export function senses(entry, limit = 4, full = false) {
  const main = entry.senses.filter(usual).slice(0, limit), others = entry.senses.filter(s => !main.includes(s));
  const list = some => el("ol", { class: "senses" }, some.map(s => {
    const about = [...(s.pos_text || []).slice(0, 2), ...(s.misc_text || []).filter((_, i) => !(s.short_for && s.misc?.[i] === "abbr"))].map(short).join(", ");
    return el("li", {},
      el("span", { class: "gloss" }, s.gloss.join("; ")),
      about && el("span", { class: "pos" }, about),
      s.short_for ? el("span", { class: "short-for" }, t("short for"), " ", ruby(s.short_for[0], s.short_for[1]), speakButton(s.short_for[1], t("Listen"))) : null,
      full && s.info?.length ? el("span", { class: "info" }, s.info.join("; ")) : null,
      full && s.example?.[0] ? el("span", { class: "example" }, ja(s.example[0]), el("span", {}, s.example[1])) : null);
  }));
  return el("div", { class: "meanings" }, list(main), others.length ? el("details", { class: "less" },
    el("summary", {}, plural(others.length, "{n} less common meaning", "{n} less common meanings")), list(others)) : "");
}

const readings = (label, list) => !list.length ? "" : el("p", { class: "soft readings-row" }, label, " ",
  list.slice(0, 4).map(r => el("button", { type: "button", class: "reading-chip", lang: "ja", title: t("Listen"), onclick: e => pronounce(r, e.currentTarget) }, r)));

export function kanjiBlock(list) {
  if (!list.length) return [];
  return [el("h3", {}, pair("漢字", t("Kanji"))), el("ul", { class: "kanji" }, list.map(k => el("li", {},
    ja(k.literal, "genko"),
    el("div", {},
      el("p", {}, k.meaning.slice(0, 4).join(", ")),
      readings(t("On"), k.on),
      readings(t("Kun"), k.kun),
      el("p", { class: "soft small" }, [k.strokes && plural(k.strokes, "{n} stroke", "{n} strokes"), k.grade && (k.grade <= 6 ? t("school year {n}", { n: k.grade }) : t("secondary school")), k.jlpt && t("old JLPT {n}", { n: k.jlpt })].filter(Boolean).join(" · ")))))) ];
}
