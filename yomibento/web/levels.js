// The four levels and what each one changes. Used at first start and in Settings.
import { el, ja, msg, t } from "./common.js";

export const LEVELS = [
  ["beginner", msg("Beginner"), "入門", msg("Learning kana and first words."), msg("Romaji beside every reading. Kana practice in the menu.")],
  ["intermediate", msg("Intermediate"), "初級・中級", msg("Kana is comfortable, kanji is growing."), msg("Kana readings, no romaji. Kana practice in the menu.")],
  ["advanced", msg("Advanced"), "上級", msg("You read most text and look some words up."), msg("Kana practice leaves the menu.")],
  ["fluent", msg("Fluent"), "流暢", msg("You only check a nuance now and then."), msg("Kana practice leaves the menu.")],
];

export function levelChoice(current, pick) {
  return el("div", { class: "levels", role: "group", "aria-label": t("Your level") }, LEVELS.map(([id, name, jp, who, what]) =>
    el("button", { type: "button", "aria-pressed": String(id === current), onclick: () => pick(id) },
      ja(jp, "level-jp"), el("span", { class: "level-name" }, t(name)), el("span", {}, t(who)), el("span", { class: "soft" }, t(what)))));
}
