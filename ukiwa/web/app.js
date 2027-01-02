// The frame around the pages: navigation, first start, sign-in and live updates.
import { $, api, art, el, ja, keepOffline, memory, msg, offline, pair, speak, t, toast, told, trouble } from "./common.js";
import introduction from "./intro.js";
import practice from "./practice.js";
import words from "./words.js";
import add from "./add.js";
import kana from "./kana-page.js";
import lines from "./lines.js";
import settings from "./settings.js";
import report from "./report.js";
import { scrollbar } from "./scrollbar.js";

const PAGES = [["practice", "練習", msg("Practice"), practice], ["words", "言葉", msg("Words"), words], ["add", "追加", msg("Add"), add],
  ["kana", "かな", msg("Kana"), kana], ["lines", "台詞", msg("Lines"), lines], ["settings", "設定", msg("Settings"), settings]];
// Opened by the overlay, or from a line; not in the menu.
const REPORT = ["report", "報告", msg("Report a problem"), report];
const NAME = "Ukiwa Study", KANA = "うきわ", TAGLINE = msg("Read anything in Japanese. Keep the words.");
// The product's logo, where it presents itself.
const logo = () => el("img", { class: "logo", src: "ukiwa.svg", alt: "" });
const main = $("#main"), nav = $("#nav");
let current = null, view = null, turn = 0, live = null, introducing = false;

const app = {
  state: null,
  dress,
  romaji: () => app.state.level === "beginner",
  kana: () => app.state.level !== "advanced",
  async refresh() {
    Object.assign(app.state, await api("state"));
    dress();
    if (await speak(app.state.language)) await relabel();
    else menu();
  },
};

// The theme chosen in Settings, and light or dark when not as the system has it. Also kept here, for what is drawn
// before the server answers.
function dress({ theme, appearance } = app.state) {
  const root = document.documentElement;
  root.dataset.look = theme;
  if (["light", "dark"].includes(appearance)) root.dataset.theme = appearance; else delete root.dataset.theme;
  memory.set("look", theme);
  memory.set("theme", root.dataset.theme || "");
  $("meta[name=theme-color]").content = getComputedStyle(root).getPropertyValue("--nav").trim();
}
dress({ theme: memory.get("look") || "grape", appearance: memory.get("theme") });

function menu() {
  const { progress, sync, hosted } = app.state;
  nav.hidden = introducing;
  nav.setAttribute("aria-label", t("Pages"));
  nav.replaceChildren(
    el("a", { class: "brand", href: "#practice" }, logo(), ja(KANA)),
    el("ul", {}, PAGES.filter(([id]) => id !== "kana" || app.kana()).map(([id, jp, name]) =>
      el("li", { class: "nav-" + id }, el("a", { href: "#" + id, "aria-current": id === current ? "page" : false },
        ja(jp), el("span", {}, t(name)), id === "practice" && progress.due > 0 ? el("span", { class: "due", "aria-label": t(", {n} due", { n: progress.due }) }, progress.due > 999 ? "999+" : progress.due) : null,
        id === "settings" && app.state.update ? el("span", { class: "fresh" }, el("span", { class: "sr" }, t(", there is a new version"))) : null)))),
    el("p", { class: "sync" + (sync.error ? " error" : "") }, sync.error ? t("Not synced: {error}", { error: told(sync.error) }) : sync.on ? t("Synced") : hosted ? app.state.version : ""));
}

const title = page => document.title = `${t(page[2])} · ${NAME}`;

// Another language: draw what is on screen again, where it is.
async function relabel() {
  if (introducing) return view.redraw();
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
  const wait = el("div", { class: "problem", role: "status" }, el("p", { class: "soft" }, t("One moment…")));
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
  if (introducing) return;
  if (current === "report") show();
  else location.hash = "report";
}

// The overlay opened Study for a page, its own settings.
function goTo(page) {
  if (introducing || !page) return false;
  if (location.hash === "#" + page) show(); else location.hash = page;
  return true;
}

function listen() {
  live = new EventSource("/api/events");
  live.addEventListener("sync", () => app.refresh().catch(() => {}));
  // Perhaps chosen in the overlay or in the online copy: the settings page shows it too.
  live.addEventListener("settings", async () => {
    const chosen = () => app.state.theme + app.state.appearance + app.state.level, before = chosen();
    await app.refresh().catch(() => {});
    if (current === "settings" && chosen() !== before) await view?.redraw?.()?.catch(() => {});
  });
  live.addEventListener("report", toReport);
  live.addEventListener("place", e => goTo(JSON.parse(e.data)));
  live.addEventListener("update", e => {
    const facts = JSON.parse(e.data);
    if (app.state.update !== facts.latest) {
      app.state.update = facts.latest;
      menu();
    }
    view?.updated?.(facts);
  });
  // Connected again: after an update, to a newer server, which has newer pages.
  live.addEventListener("open", async () => {
    const now = await api("state").catch(() => null);
    if (now && now.version !== app.state.version) location.reload();
    else if (now?.report && current !== "report") toReport();
    else if (now?.place && location.hash !== "#" + now.place) goTo(now.place);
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

// The first start: in the computer's language, until one is chosen.
async function welcome() {
  introducing = true;
  if (app.state.new && navigator.language.startsWith("pt")) {
    await api("settings", { language: "pt" }, "PATCH").catch(() => {});
    await app.refresh().catch(() => {});
  }
  menu();
  document.title = NAME;
  view = introduction(main, app, page => {
    introducing = false;
    view = null;
    if (location.hash === "#" + page) show(); else location.hash = page;
  });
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
  if (app.state.place && location.hash !== "#" + app.state.place) return goTo(app.state.place);
  show();
}

addEventListener("hashchange", () => app.state && !introducing && show());
addEventListener("keydown", e => {
  if (!e.defaultPrevented && !e.isComposing) view?.keys?.(e);
});
scrollbar(main);
start();
