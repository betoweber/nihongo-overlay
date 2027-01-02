// How much help you get with reading, in Study and in the strip over the game. Used in the introduction and in Settings.
import { el, ja, msg, t } from "./common.js";

// 勇者 as the strip writes it: with its kana, and with romaji.
const LEVELS = [
  ["beginner", "はじめて", msg("I’m starting out"), msg("You learn the letters first"), true, true],
  ["intermediate", "かなは読める", msg("I can read kana"), msg("Only kanji get a reading"), true, false],
  ["advanced", "クリックだけ", msg("Only when I click"), msg("The screen stays clean"), false, false],
];

export function levelChoice(current, pick) {
  return el("div", { class: "helps", role: "group", "aria-label": t("How much help") }, LEVELS.map(([id, jp, name, what, kana, romaji]) =>
    el("button", { type: "button", "aria-pressed": String(id === current), onclick: () => pick(id) },
      el("span", { class: "taste", "aria-hidden": "true" }, el("span", {}, kana && ja("ゆうしゃ", "kana"), ja("勇者", "word"), romaji && el("span", { class: "ro" }, "yuusha"))),
      el("span", { class: "help-name" }, ja(jp), el("span", { class: "level-name" }, t(name)), el("span", { class: "soft" }, t(what))))));
}
