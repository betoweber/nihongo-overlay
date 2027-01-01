// Level, language, the online copy and the learner's own data.
import { api, el, heading, msg, pair, plural, pronounce, segmented, t, toast, told } from "./common.js";
import { levelChoice } from "./levels.js";

// The overlay has the same themes under the same names. One choice counts everywhere: here, there and in the online copy.
const THEMES = [
  ["grape", msg("Grape"), msg("Deep grape and candy colours. Light or dark, like your system.")],
  ["tako", msg("Tako"), msg("Lunch-box red, like an octopus sausage. Light or dark, like your system.")],
  ["matcha", msg("Matcha"), msg("Green tea. Light or dark, like your system.")],
  ["milk", msg("Milk"), msg("Light all day, with ink letters.")],
  ["plain", msg("Plain"), msg("Calm and dark.")],
];

// Kokoro's Japanese voices, and the sentence each one introduces itself with.
const VOICES = { jf_alpha: msg("Woman 1"), jf_gongitsune: msg("Woman 2"), jf_nezumi: msg("Woman 3"), jf_tebukuro: msg("Woman 4"), jm_kumo: msg("Man") };
const SAMPLE = "こんにちは。よろしくおねがいします。";

// What it is, who made it under which licence, and links.
const SOURCES = [
  [msg("Dictionary"), msg("JMdict and KANJIDIC2, property of the Electronic Dictionary Research and Development Group, used under its licence, CC BY-SA 4.0. The example words for the kana come from there too."),
    ["JMdict", "https://www.edrdg.org/wiki/index.php/JMdict-EDICT_Dictionary_Project"], ["KANJIDIC2", "https://www.edrdg.org/wiki/index.php/KANJIDIC_Project"], ["EDRDG", "https://www.edrdg.org/edrdg/licence.html"], ["CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0/"]],
  [msg("Example sentences"), msg("By the contributors of Tatoeba, CC BY 2.0 FR."), ["Tatoeba", "https://tatoeba.org"], ["CC BY 2.0 FR", "https://creativecommons.org/licenses/by/2.0/fr/"]],
  [msg("Sounds of the kana"), msg("Recorded by Fukujinzuke for Lingua Libre, CC BY 4.0. We cut the silence, made the volume even and saved them as MP3."),
    ["Wikimedia Commons", "https://commons.wikimedia.org/wiki/Category:Lingua_Libre_pronunciation_by_Fukujinzuke"], ["CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/"]],
  [msg("Voice"), msg("Kokoro-82M by hexgrad, Apache 2.0. Four of its Japanese voices learned from recordings of Koniwa, CC BY 3.0."),
    ["Kokoro-82M", "https://huggingface.co/hexgrad/Kokoro-82M"], ["Koniwa", "https://github.com/koniwa/koniwa"], ["CC BY 3.0", "https://creativecommons.org/licenses/by/3.0/"]],
  [msg("Review schedule"), msg("FSRS (py-fsrs), MIT.")],
  [msg("Overlay"), msg("Word splitting and recognition code from Jisho Lens by elianiva, MIT, with deconjugation rules from Jiten and the IPADIC model from Kuromoji, both Apache 2.0. X11 parts adapted from Bloodshot, MIT.")],
  [msg("Text recognition"), msg("PP-OCRv6 by PaddleOCR, and the same trained on comics by Kellenok, both Apache 2.0."),
    ["PaddleOCR", "https://github.com/PaddlePaddle/PaddleOCR"], ["Kellenok", "https://huggingface.co/Kellenok/PP-OCRv6_manga"]],
  [msg("Automatic translation"), msg("Sugoi V4 by MingShiba. Its terms allow research only, not commercial use."),
    ["Sugoi V4", "https://huggingface.co/entai2965/sugoi-v4-ja-en-ctranslate2/blob/main/LICENSE"]],
  // Whoever lets other people use a modified copy puts the address of its own source here, as the licence asks.
  [msg("This app"), msg("Free software, GNU AGPL 3.0 or later. Readings and automatic translations are worked out by the computer and can be wrong."),
    [msg("Source code"), "https://github.com/betoweber/yomibento"], ["GNU AGPL 3.0", "https://www.gnu.org/licenses/agpl-3.0.html"]],
];
// Each language under its own name, whatever the page speaks.
const LANGUAGES = [["en", "English", "en"], ["pt", "Português (Brasil)", "pt-BR"]];

const section = (title, jp, ...body) => el("section", { class: "setting" }, el("h2", {}, pair(jp, title)), el("div", {}, ...body));

const UPDATES = [["auto", msg("Automatic"), msg("New versions are installed when you close Study.")],
  ["ask", msg("Just tell me"), msg("Study looks once a day and says when there is a new version.")],
  ["off", msg("Off"), msg("Study does not look for new versions.")]];

// The pressed keys as the overlay writes them, or nothing while they are not a whole shortcut: a letter or
// digit with Ctrl, Alt or Meta, or a function key.
function shortcut(e) {
  const typed = /^[a-z0-9]$/i.test(e.key) ? e.key.toUpperCase() : /^(?:Key|Digit)(.)$/.exec(e.code)?.[1];
  const key = typed || (e.code === "Space" ? "space" : /^F[1-9]\d?$/.test(e.key) ? e.key : "");
  const held = [["Ctrl", e.ctrlKey], ["Alt", e.altKey], ["Shift", e.shiftKey], ["Meta", e.metaKey]].filter(x => x[1]).map(x => x[0]);
  return key && (key[0] === "F" && key.length > 1 || e.ctrlKey || e.altKey || e.metaKey) ? [...held, key].join("+") : "";
}

export default async function settings(box, app) {
  const hosted = app.state.hosted;
  let s = await api("settings"), news = hosted ? null : await api("update"), computer = hosted ? null : await api("computer"), listening = null, said = null;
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
    const { on, error, version, update } = app.state.sync;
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
      el("p", { class: error ? "error" : "soft", role: "status" }, error ? t("Not synced: {error}", { error: told(error) }) : update === "updating" ? t("The online copy is getting this version too. It takes a moment.")
        : update === "rebuild" ? t("Synced, but the online copy is an older version. Build it again on your server, as the README says.")
        : on ? [t("Synced."), version && " " + t("Version {version}", { version })] : s.sync_url ? t("Waiting for the first sync.") : t("Off.")));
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

  // Choosing a voice lets it speak, so that it is chosen by ear.
  function voices() {
    const choose = async voice => {
      await set({ voice });
      const pressed = box.querySelector(".voices [aria-pressed=true]");
      pressed?.focus({ preventScroll: true });
      pronounce(SAMPLE, pressed);
    };
    return section(t("Voice"), "声",
      el("div", { class: "looks voices", role: "group", "aria-label": t("Voice") }, s.voices.map(id =>
        el("button", { type: "button", "aria-pressed": String(id === s.voice), onclick: () => choose(id) }, t(VOICES[id])))),
      el("p", { class: "soft" }, t("Says the words and lines, here and in the overlay.")));
  }

  // What came of the new shortcut stands beside it.
  async function choose(keys) {
    try {
      computer = await api("computer", { key: keys }, "PATCH");
      said = computer.done ? { text: t("Saved") } : { text: t("Another program already uses {keys}.", { keys }), wrong: true };
    } catch (e) { said = { text: e.message, wrong: true }; }
    drawKeys();
  }

  // The overlay's shortcut and what starts with the computer. The overlay's own settings show them too.
  async function change(body, refused) {
    try {
      computer = await api("computer", body, "PATCH");
      toast(computer.done ? t("Saved") : refused);
    } catch (e) { toast(e.message); }
    draw();
  }

  function listen() {
    const stop = () => {
      listening = null;
      clearTimeout(timer);
      clearInterval(look);
      api("computer/listen", { on: false }).catch(() => {});
      removeEventListener("keydown", pressed, true);
      removeEventListener("blur", cancel);
    };
    const cancel = () => { stop(); drawKeys(); };
    const pressed = e => {
      e.preventDefault();
      e.stopImmediatePropagation();
      if (e.key === "Escape") return cancel();
      const keys = shortcut(e);
      if (!keys) return;
      if (keys === computer.key) return same();
      stop();
      choose(keys);
    };
    const same = () => {
      said = { text: t("This is already the shortcut."), wrong: true };
      cancel();
    };
    const timer = setTimeout(cancel, 15000);
    // The desktop keeps the shortcut in use to itself: the overlay says when it was pressed.
    api("computer/listen", { on: true }).catch(() => {});
    const look = setInterval(async () => {
      const { pressed } = await api("computer/pressed").catch(() => ({}));
      if (pressed && listening === stop) same();
    }, 250);
    addEventListener("keydown", pressed, true);
    addEventListener("blur", cancel);
    listening = stop;
    said = null;
    drawKeys();
  }

  const keys = () => section(t("Shortcut"), "ショートカット",
    computer.listens === "unbound" ? el("p", { class: "soft" }, t("In your system's keyboard settings, bind the command “yomibento toggle” to a key."))
      : el("div", { class: "shortcut" },
        el("p", {}, t("Capture text or close")),
        listening ? el("p", { class: "waiting", role: "status" }, t("Press the new keys… (Esc cancels)"))
          : el("p", { class: "keycaps" }, computer.key.split("+").filter(Boolean).map(k => el("kbd", {}, k))),
        listening ? null : el("button", { type: "button", onclick: listen }, t("Change")),
        said && el("p", { class: "said " + (said.wrong ? "error" : "soft"), role: "status" }, said.text)));

  function drawKeys() {
    const old = list.querySelector(".shortcut")?.closest(".setting");
    if (!old) return;
    const held = old.contains(document.activeElement), made = keys();
    old.replaceWith(made);
    if (held) made.querySelector("button")?.focus({ preventScroll: true });
  }

  function starts() {
    const one = (name, text) => el("label", { class: "check" },
      el("input", { type: "checkbox", checked: computer[name], onchange: e => change({ [name]: e.target.checked }, t("That did not work.")) }), text);
    return section(t("Start with the computer"), "起動",
      el("div", {}, computer.overlay === null ? null : one("overlay", t("Yomibento, the overlay over the game")), one("study", t("Yomibento Study, this window"))));
  }

  // Changed in the overlay meanwhile.
  async function back() {
    const now = await api("computer").catch(() => computer), { done, ...before } = computer;
    if (listening || JSON.stringify(now) === JSON.stringify(before)) return;
    computer = now;
    draw();
  }
  if (!hosted) addEventListener("focus", back);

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

  const list = el("div", { class: "settings" });
  function draw() {
    // Drawn again after a change, the same control keeps the keyboard.
    const controls = () => [...box.querySelectorAll("button, input, a")];
    const focused = controls().indexOf(document.activeElement), at = scrollY;
    // The same list with new content: it would fade in again, like a page that opens.
    box.querySelector(".page-head")?.remove();
    box.prepend(heading("設定", t("Settings")));
    if (!list.isConnected) box.append(list);
    list.replaceChildren(...[
      section(t("Your level"), "レベル", levelChoice(s.level, level => set({ level }))),
      languages(),
      looks(),
      s.voices.length > 1 ? voices() : null,
      computer?.listens ? keys() : null,
      hosted ? null : starts(),
      hosted ? section(t("Online copy"), "同期", el("p", {}, el("b", {}, t("Version {version}", { version: app.state.version })))) : online(),
      hosted ? null : updates(),
      app.kana() ? null : section(t("Kana"), "かな", el("p", {}, el("a", { href: "#kana" }, t("Kana practice and chart")))),
      section(t("Your data"), "書き出し", el("p", { class: "soft" }, t("Take your words with you. Restoring adds what is missing and changes nothing else.")),
        el("div", { class: "actions" },
          el("a", { class: "button", href: "/api/export/anki", download: "yomibento-anki.txt" }, t("Export for Anki")),
          el("a", { class: "button", href: "/api/export/json", download: "yomibento-backup.json" }, t("Full backup")),
          el("button", { onclick: () => file.click() }, t("Restore a backup")), file)),
      section(t("Sources"), "出典", el("dl", { class: "sources" }, SOURCES.map(([name, text, ...links]) => [el("dt", {}, t(name)),
        el("dd", {}, t(text), links.map(([label, href], i) => [i ? " · " : " ", el("a", { href, target: "_blank", rel: "noopener" }, t(label))]).flat())]).flat())),
    ].filter(Boolean));
    controls()[focused]?.focus({ preventScroll: true });
    if (scrollY !== at) scrollTo({ top: at, behavior: "instant" });
  }
  draw();
  return {
    leave() {
      listening?.();
      removeEventListener("focus", back);
    },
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
