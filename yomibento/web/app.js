// The frame around the pages: navigation, first start, sign-in and live updates.
import { $, api, art, el, ja, keepOffline, memory, msg, offline, pair, speak, t, toast, told, trouble } from "./common.js";
import { levelChoice } from "./levels.js";
import practice from "./practice.js";
import words from "./words.js";
import add from "./add.js";
import kana from "./kana-page.js";
import lines from "./lines.js";
import settings from "./settings.js";
import report from "./report.js";
import { scrollbar } from "./scrollbar.js";

// To check light or dark without changing the system: localStorage.theme = "dark" or "light".
if (memory.get("theme")) document.documentElement.dataset.theme = memory.get("theme");

const PAGES = [["practice", "練習", msg("Practice"), practice], ["words", "言葉", msg("Words"), words], ["add", "追加", msg("Add"), add],
  ["kana", "かな", msg("Kana"), kana], ["lines", "台詞", msg("Lines"), lines], ["settings", "設定", msg("Settings"), settings]];
// Opened by the overlay, or from a line; not in the menu.
const REPORT = ["report", "報告", msg("Report a problem"), report];
const NAME = "Yomibento Study", KANA = "よみべんとう", TAGLINE = msg("Read your games. Pack the words.");
// The product's logo, where it presents itself. Inside the pages it is the mascot's drawings.
const logo = () => el("img", { class: "logo", src: "icon.svg", alt: "" });
const main = $("#main"), nav = $("#nav");
let current = null, view = null, turn = 0, live = null;

const app = {
  state: null,
  romaji: () => app.state.level === "beginner",
  kana: () => !["advanced", "fluent"].includes(app.state.level),
  async refresh() {
    Object.assign(app.state, await api("state"));
    dress();
    if (await speak(app.state.language)) await relabel();
    else menu();
  },
};

// The theme chosen in Settings. Also kept here, for what is drawn before the server answers.
function dress(theme = app.state.theme) {
  document.documentElement.dataset.look = theme;
  memory.set("look", theme);
  $("meta[name=theme-color]").content = getComputedStyle(document.documentElement).getPropertyValue("--nav").trim();
}
if (memory.get("look")) dress(memory.get("look"));

function menu() {
  const { progress, sync, hosted } = app.state;
  nav.hidden = !app.state.level; // the first start has no menu yet
  nav.setAttribute("aria-label", t("Pages"));
  nav.replaceChildren(
    el("a", { class: "brand", href: "#practice" }, logo(), ja(KANA), el("span", {}, el("b", {}, NAME.slice(0, 4)), el("b", {}, NAME.slice(4, 9)), NAME.slice(9))),
    el("ul", {}, PAGES.filter(([id]) => id !== "kana" || app.kana()).map(([id, jp, name]) =>
      el("li", { class: "nav-" + id }, el("a", { href: "#" + id, "aria-current": id === current ? "page" : false },
        ja(jp), el("span", {}, t(name)), id === "practice" && progress.due > 0 ? el("span", { class: "due", "aria-label": t(", {n} due", { n: progress.due }) }, progress.due > 999 ? "999+" : progress.due) : null,
        id === "settings" && app.state.update ? el("span", { class: "fresh" }, el("span", { class: "sr" }, t(", there is a new version"))) : null)))),
    el("p", { class: "sync" + (sync.error ? " error" : "") }, sync.error ? t("Not synced: {error}", { error: told(sync.error) }) : sync.on ? t("Synced") : hosted ? app.state.version : ""));
}

const title = page => document.title = `${t(page[2])} · ${NAME}`;

// Another language: draw what is on screen again, where it is.
async function relabel() {
  if (!app.state.level) return welcome();
  menu();
  title([...PAGES, REPORT].find(p => p[0] === current) || PAGES[0]);
  if (view?.redraw) return view.redraw();
  const at = scrollY;
  await show();
  scrollTo(0, at);
}

async function show() {
  const [id, argument] = location.hash.slice(1).split("/");
  const page = [...PAGES, REPORT].find(p => p[0] === id) || PAGES[0];
  const mine = ++turn;
  view?.leave?.();
  view = null;
  current = page[0];
  title(page);
  menu();
  const box = el("div", { class: "page page-" + current });
  main.replaceChildren(box);
  scrollTo(0, 0);
  // Only when the answer is slow in coming.
  const wait = el("div", { class: "problem", role: "status" }, art("thinking"), el("p", { class: "soft" }, t("One moment…")));
  const slow = setTimeout(() => box.childElementCount || box.append(wait), 500);
  try {
    const made = await page[3](box, app, argument && decodeURIComponent(argument));
    if (mine === turn) view = made || {};
    else made?.leave?.();
  } catch (e) {
    if (e.status === 401) return login();
    box.replaceChildren(el("div", { class: "problem", role: "alert" }, trouble(e.message), el("h1", {}, t("This page could not be shown")), el("p", {}, e.message),
      el("button", { class: "primary", onclick: show }, t("Try again"))));
  } finally {
    clearTimeout(slow);
    wait.remove();
  }
}

// A problem was told in the overlay.
function toReport() {
  if (!app.state.level) return;
  if (current === "report") show();
  else location.hash = "report";
}

function listen() {
  live = new EventSource("/api/events");
  live.addEventListener("sync", () => app.refresh().catch(() => {}));
  // Perhaps chosen in the overlay or in the online copy: the settings page shows it too.
  live.addEventListener("settings", async () => {
    const chosen = () => app.state.theme + app.state.level, before = chosen();
    await app.refresh().catch(() => {});
    if (current === "settings" && chosen() !== before) await view?.redraw?.()?.catch(() => {});
  });
  live.addEventListener("report", toReport);
  live.addEventListener("update", e => {
    const facts = JSON.parse(e.data);
    if (app.state.update !== facts.latest) {
      app.state.update = facts.latest;
      if (app.state.level) menu();
    }
    view?.updated?.(facts);
  });
  // Connected again: after an update, to a newer server, which has newer pages.
  live.addEventListener("open", async () => {
    const now = await api("state").catch(() => null);
    if (now && now.version !== app.state.version) location.reload();
    else if (now?.report && current !== "report") toReport();
  });
  // Something changed, here or in the overlay. Pages update in place.
  live.addEventListener("study", async () => {
    await app.refresh().catch(() => {});
    view?.refresh?.()?.catch(() => {});
  });
}

// A screen on its own: no navigation.
function alone(...content) {
  view?.leave?.();
  view = null;
  nav.hidden = true;
  main.replaceChildren(el("div", { class: "alone" }, ...content));
}

function welcome() {
  alone(art("welcome"), el("div", {}, el("p", { class: "name" }, pair(KANA, NAME)), el("p", { class: "soft" }, t(TAGLINE))), el("h1", {}, pair("日本語はどのくらい読めますか", t("How much Japanese do you read?"))),
    el("p", { class: "soft" }, t("This sets how much help you see. You can change it in Settings.")),
    levelChoice("", async level => {
      try {
        await api("settings", { level }, "PATCH");
        await app.refresh();
        if (location.hash === "#practice") show(); else location.hash = "practice";
      } catch (e) { toast(e.message); }
    }));
}

function login() {
  const input = el("input", { id: "password", type: "password", name: "password", autocomplete: "current-password", required: true });
  alone(logo(), el("div", {}, el("h1", {}, pair(KANA, NAME)), el("p", { class: "soft" }, t(TAGLINE))), el("form", { class: "stacked", onsubmit: async e => {
    e.preventDefault();
    try { await api("login", { password: input.value }); start(); } catch (x) { toast(x.message); }
  } }, el("label", { for: "password" }, t("Password")), input, el("button", { class: "primary" }, t("Sign in"))));
}

async function start() {
  // Until the server answers, the language chosen last time.
  await speak(memory.get("language"));
  try {
    app.state = await api("state");
  } catch (e) {
    if (e.status === 401) return login();
    return alone(offline(), el("h1", {}, t("The app is not answering")), el("p", {}, t("Close this window and open {name} again.", { name: NAME })), el("button", { class: "primary", onclick: start }, t("Try again")));
  }
  dress();
  await speak(app.state.language);
  keepOffline();
  if (!live) listen();
  if (!app.state.level) return welcome();
  if (app.state.report && !location.hash.startsWith("#report")) return toReport();
  show();
}

addEventListener("hashchange", () => app.state?.level && show());
addEventListener("keydown", e => {
  if (!e.defaultPrevented && !e.isComposing) view?.keys?.(e);
});
scrollbar(main);
start();
