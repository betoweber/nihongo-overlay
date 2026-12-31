// Level, language, the online copy and the learner's own data.
import { api, el, heading, msg, pair, plural, segmented, t, toast, told } from "./common.js";
import { levelChoice } from "./levels.js";

// The overlay has the same themes under the same names. One choice counts everywhere: here, there and in the online copy.
const THEMES = [
  ["grape", msg("Grape"), msg("Deep grape and candy colours. Light or dark, like your system.")],
  ["tako", msg("Tako"), msg("Lunch-box red, like an octopus sausage. Light or dark, like your system.")],
  ["matcha", msg("Matcha"), msg("Green tea. Light or dark, like your system.")],
  ["milk", msg("Milk"), msg("Light all day, with ink letters.")],
  ["plain", msg("Plain"), msg("Calm and dark.")],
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

const UPDATES = [["auto", msg("Automatic"), msg("New versions are installed when you close Study.")],
  ["ask", msg("Tell me"), msg("Study looks once a day and says when there is a new version.")],
  ["off", msg("Off"), msg("Study does not look for new versions.")]];

export default async function settings(box, app) {
  const hosted = app.state.hosted;
  let s = await api("settings"), news = hosted ? null : await api("update");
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

  const ask = async what => {
    try { news = await api("update", { do: what }); } catch (e) { return toast(e.message); }
    fresh();
  };

  // What is known about new versions, and what can be done about it.
  function newest() {
    const { version, latest, state, done, error, page, by_itself, checked } = news;
    const busy = ["checking", "downloading", "installing", "restarting"].includes(state);
    const said = error ? told(error)
      : state === "checking" ? t("Looking for a new version…")
      : state === "downloading" ? t("Downloading version {version}… {done}%", { version: latest, done })
      : state === "installing" ? t("Installing. This takes a moment.")
      : state === "restarting" ? t("Study is opening again.")
      : state === "ready" ? t("Version {version} is ready. It is installed when you close Study.", { version: latest })
      : latest ? t("Version {version} is available.", { version: latest })
      : checked ? t("This is the newest version.") : "";
    return el("div", { class: "newest" },
      el("p", {}, el("b", {}, t("Version {version}", { version }))),
      said && el("p", { class: error ? "error" : "soft", role: "status" }, said),
      state === "downloading" && el("progress", { max: 100, value: done, "aria-label": t("Download") }),
      el("div", { class: "actions" },
        latest && by_itself && el("button", { class: "primary", disabled: busy, onclick: () => ask("install") }, t("Update now")),
        el("button", { disabled: busy, onclick: () => ask("check") }, t("Look for a new version")),
        latest && el("a", { class: "button", href: page, target: "_blank", rel: "noopener" }, by_itself ? t("What is new") : t("Open the download page"))));
  }
  function fresh() {
    const old = box.querySelector(".newest");
    if (!old) return;
    const at = [...old.querySelectorAll("button")].indexOf(document.activeElement), made = newest();
    old.replaceWith(made);
    if (at >= 0) (made.querySelectorAll("button")[at] || made.querySelector("button"))?.focus({ preventScroll: true });
  }
  const updates = () => section(t("New versions"), "更新", newest(),
    segmented(t("New versions"), UPDATES.map(([id, name]) => [id, t(name)]), s.updates, updates => set({ updates })),
    el("p", { class: "soft" }, t(UPDATES.find(x => x[0] === s.updates)[2])));

  function draw() {
    // Drawn again after a change, the same control keeps the keyboard.
    const controls = () => [...box.querySelectorAll("button, input, a")];
    const focused = controls().indexOf(document.activeElement);
    box.replaceChildren(heading("設定", t("Settings")), el("div", { class: "settings" }, ...[
      section(t("Your level"), "レベル", levelChoice(s.level, level => set({ level }))),
      languages(),
      looks(),
      hosted ? null : online(),
      hosted ? null : updates(),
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
    updated(facts) {
      news = facts;
      fresh();
    },
    // The language changed, perhaps in another window.
    async redraw() {
      s = await api("settings");
      draw();
    },
  };
}
