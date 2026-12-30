// Level, language, the online copy and the learner's own data.
import { api, el, heading, msg, pair, plural, segmented, t, toast, told } from "./common.js";
import { levelChoice } from "./levels.js";

// The overlay has the same themes under the same names; each program keeps its own choice.
const THEMES = [
  ["grape", msg("Grape"), msg("Deep grape and candy colours. Light or dark, like your system.")],
  ["tako", msg("Tako"), msg("Lunch-box red, like an octopus sausage. Light or dark, like your system.")],
  ["matcha", msg("Matcha"), msg("Green tea. Light or dark, like your system.")],
  ["milk", msg("Milk"), msg("Light all day, with ink letters.")],
  ["plain", msg("Plain"), msg("Calm and dark, without the mascot.")],
];

const SOURCES = [
  [msg("Dictionary"), msg("JMdict and KANJIDIC2, by the Electronic Dictionary Research and Development Group, CC BY-SA 4.0.")],
  [msg("Example sentences"), msg("Tatoeba, CC BY.")],
  [msg("Review schedule"), msg("FSRS (py-fsrs), MIT.")],
  [msg("Overlay"), msg("Word splitting and recognition code from Jisho Lens by elianiva, MIT, with deconjugation rules from Jiten and the IPADIC model from Kuromoji, both Apache 2.0. X11 parts adapted from Bloodshot, MIT.")],
  [msg("Models"), msg("PaddleOCR text recognition, Apache 2.0. Sugoi V4 translation, for non-commercial use only.")],
  [msg("This app"), msg("MIT licence. Readings and automatic translations are worked out by the computer and can be wrong.")],
];
// Each language under its own name, whatever the page speaks.
const LANGUAGES = [["en", "English", "en"], ["pt", "Português (Brasil)", "pt-BR"]];

const section = (title, jp, ...body) => el("section", { class: "setting" }, el("h2", {}, pair(jp, title)), el("div", {}, ...body));

export default async function settings(box, app) {
  let s = await api("settings");
  async function set(body, said = msg("Saved")) {
    try {
      s = await api("settings", body, "PATCH");
      await app.refresh();
      draw();
      toast(t(said));
    } catch (e) { toast(e.message); }
  }

  function online() {
    const url = el("input", { id: "sync-url", type: "url", value: s.sync_url, placeholder: "https://" });
    const password = el("input", { id: "sync-password", type: "password", autocomplete: "off", placeholder: s.sync_password ? t("Saved. Leave empty to keep it") : "" });
    const { on, error } = app.state.sync;
    return section(t("Online copy"), "同期",
      el("p", { class: "soft" }, t("Keeps your words and progress on your own server too, so you can practise on a phone.")),
      el("form", { class: "stacked", onsubmit: e => {
        e.preventDefault();
        set({ sync_url: url.value.trim(), ...(password.value ? { sync_password: password.value } : {}) });
      } },
        el("label", { for: "sync-url" }, t("Server address")), url,
        el("label", { for: "sync-password" }, t("Password")), password,
        el("div", { class: "actions" }, el("button", { class: "primary" }, t("Save")),
          s.sync_url && el("button", { type: "button", onclick: () => set({ sync_url: "", sync_password: "" }, msg("Online copy turned off")) }, t("Turn off")))),
      el("p", { class: error ? "error" : "soft", role: "status" }, error ? t("Not synced: {error}", { error: told(error) }) : on ? t("Synced.") : s.sync_url ? t("Waiting for the first sync.") : t("Off.")));
  }

  const file = el("input", { type: "file", accept: ".json,application/json", hidden: true, onchange: async () => {
    try {
      const { count } = await api("import", { data: JSON.parse(await file.files[0].text()) });
      await app.refresh();
      toast(count ? plural(count, "Added {n} missing item", "Added {n} missing items") : t("Everything in it was already here"));
    } catch (e) { toast(e instanceof SyntaxError ? t("That file is not a backup made here.") : e.message); }
    file.value = "";
  } });

  function looks() {
    const choose = async theme => {
      await set({ theme });
      box.querySelector(".looks [aria-pressed=true]")?.focus({ preventScroll: true });
    };
    return section(t("Theme"), "色",
      el("div", { class: "looks", role: "group", "aria-label": t("Theme") }, THEMES.map(([id, name]) =>
        el("button", { type: "button", "aria-pressed": String(id === s.theme), onclick: () => choose(id) },
          el("span", { class: "swatch", "data-look": id, "aria-hidden": "true" }), t(name)))),
      el("p", { class: "soft" }, t(THEMES.find(x => x[0] === s.theme)[2])));
  }

  function languages() {
    const choice = segmented(t("Language"), LANGUAGES, s.language, language => set({ language }));
    LANGUAGES.forEach(([, , tag], i) => choice.children[i].lang = tag);
    return section(t("Language"), "言語", choice,
      el("p", { class: "soft" }, t("Dictionary meanings and line translations stay in English, like their sources.")));
  }

  function draw() {
    // Drawn again after a change, the same control keeps the keyboard.
    const controls = () => [...box.querySelectorAll("button, input, a")];
    const focused = controls().indexOf(document.activeElement);
    box.replaceChildren(heading("設定", t("Settings")), el("div", { class: "settings" }, ...[
      section(t("Your level"), "レベル", levelChoice(s.level, level => set({ level }))),
      languages(),
      looks(),
      app.state.hosted ? null : online(),
      app.kana() ? null : section(t("Kana"), "かな", el("p", {}, el("a", { href: "#kana" }, t("Kana practice and chart")))),
      section(t("Your data"), "書き出し", el("p", { class: "soft" }, t("Take your words with you. Restoring adds what is missing and changes nothing else.")),
        el("div", { class: "actions" },
          el("a", { class: "button", href: "/api/export/anki", download: "yomibento-anki.txt" }, t("Export for Anki")),
          el("a", { class: "button", href: "/api/export/json", download: "yomibento-backup.json" }, t("Full backup")),
          el("button", { onclick: () => file.click() }, t("Restore a backup")), file)),
      section(t("Sources"), "出典", el("dl", { class: "sources" }, SOURCES.map(([name, text]) => [el("dt", {}, t(name)), el("dd", {}, t(text))]).flat())),
    ].filter(Boolean)));
    controls()[focused]?.focus({ preventScroll: true });
  }
  draw();
  return {
    // The language changed, perhaps in another window.
    async redraw() {
      s = await api("settings");
      draw();
    },
  };
}
