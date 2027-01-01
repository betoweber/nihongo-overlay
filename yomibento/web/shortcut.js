// The shortcut that reads the screen: waiting for a new one. Used by Settings and by the introduction.
import { api, el } from "./common.js";

// The pressed keys as the overlay writes them, or nothing while they are not a whole shortcut: a letter or
// digit with Ctrl, Alt or Meta, or a function key.
function shortcut(e) {
  const typed = /^[a-z0-9]$/i.test(e.key) ? e.key.toUpperCase() : /^(?:Key|Digit)(.)$/.exec(e.code)?.[1];
  const key = typed || (e.code === "Space" ? "space" : /^F[1-9]\d?$/.test(e.key) ? e.key : "");
  const held = [["Ctrl", e.ctrlKey], ["Alt", e.altKey], ["Shift", e.shiftKey], ["Meta", e.metaKey]].filter(x => x[1]).map(x => x[0]);
  return key && (key[0] === "F" && key.length > 1 || e.ctrlKey || e.altKey || e.metaKey) ? [...held, key].join("+") : "";
}

export const keycaps = (keys, more = "") => el("span", { class: "keycaps " + more }, keys.split("+").filter(Boolean).map(k => el("kbd", {}, k)));

// Waits for other keys than `current`. `end` gets them, or `current` when they are the same, or "" when nothing came
// of it. Answers with what stops the waiting.
export function catchKeys(current, end) {
  const stop = () => {
    clearTimeout(timer);
    clearInterval(look);
    api("computer/listen", { on: false }).catch(() => {});
    removeEventListener("keydown", pressed, true);
    removeEventListener("blur", cancel);
  };
  const finish = keys => { stop(); end(keys); };
  const cancel = () => finish("");
  const pressed = e => {
    e.preventDefault();
    e.stopImmediatePropagation();
    const keys = e.key === "Escape" ? "" : shortcut(e);
    if (keys || e.key === "Escape") finish(keys);
  };
  const timer = setTimeout(cancel, 15000);
  // The desktop keeps the shortcut in use to itself: the overlay says when it was pressed.
  api("computer/listen", { on: true }).catch(() => {});
  const look = setInterval(async () => {
    const { pressed } = await api("computer/pressed").catch(() => ({}));
    if (pressed) finish(current);
  }, 250);
  addEventListener("keydown", pressed, true);
  addEventListener("blur", cancel);
  return stop;
}
