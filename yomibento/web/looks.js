// The colours, and whether they are light or dark. Used in the introduction and in Settings.
import { el, msg, pair, segmented, t } from "./common.js";

// The overlay has the same themes under the same names. One choice counts everywhere: here, there and in the online copy.
const THEMES = [
  ["grape", msg("Grape"), msg("Deep grape and candy colours.")],
  ["tako", msg("Azuki"), msg("Red, like sweet beans.")],
  ["matcha", msg("Matcha"), msg("Green tea.")],
  ["milk", msg("Milk"), msg("Light all day, with ink letters."), "light"],
  ["plain", msg("Plain"), msg("Calm and dark."), "dark"],
];
// For Study; the overlay lies over a game and keeps its dark sheet.
const APPEARANCES = [["auto", "自動", msg("Automatic")], ["light", "明るい", msg("Light")], ["dark", "暗い", msg("Dark")]];

/** `pick` gets what changes: {theme} or {appearance}. `small` leaves out the names and what they are like. */
export function looksChoice({ theme, appearance }, pick, small = false) {
  const [, , about, only] = THEMES.find(x => x[0] === theme);
  const light = segmented(t("Light or dark"), APPEARANCES.map(([id, jp, name]) => [id, pair(jp, t(name))]), only || appearance, appearance => pick({ appearance }));
  light.classList.add("light-dark");
  if (only) [...light.children].forEach(b => b.disabled = true); // this theme has one of the two
  return [
    el("div", { class: "looks" + (small ? " small" : ""), role: "group", "aria-label": t("Theme") }, THEMES.map(([id, name]) =>
      el("button", { type: "button", "aria-pressed": String(id === theme), onclick: () => pick({ theme: id }), ...(small ? { "aria-label": t(name), title: t(name) } : {}) },
        el("span", { class: "swatch", "data-look": id, "aria-hidden": "true" }), small ? null : t(name)))),
    light,
    small ? null : el("p", { class: "soft" }, t(about)),
  ];
}
