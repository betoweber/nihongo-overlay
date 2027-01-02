// The introduction: what this is, how much help one wants, and the first word, read with the real shortcut and the
// real strip where there is one. The overlay tells how far it came (startup.py).
import { api, el, icon, iconButton, ja, msg, pair, ruby, saveButton, speakButton, t, toast } from "./common.js";
import { levelChoice } from "./levels.js";
import { looksChoice } from "./looks.js";
import { catchKeys, keycaps } from "./shortcut.js";

// The line of the game: [text, kana, kind, dictionary number, meaning, dictionary word, its kana]
const LINE = [["勇者", "ゆうしゃ", "noun", 1539800, msg("hero")], ["よ", "", "particle"], ["、"], ["この", "", "other"], ["村", "むら", "noun", 1406820, msg("village")], ["を", "", "particle"],
  ["救ってくれない", "すくってくれない", "verb", 1229060, msg("to save"), "救う", "すくう"], ["か", "", "particle"], ["。"]];
const TEXT = LINE.map(w => w[0]).join(""), TRANSLATION = "Hero, won't you save this village?";
const MAC = /^Mac/.test(navigator.platform);
const PATIENCE = 12000; // then perhaps the keys do nothing here

let name;
// The logo with its name, whose letters take the colour of the text.
const mark = async () => {
  name ||= fetch("/name.svg").then(r => r.text()).then(text => new DOMParser().parseFromString(text, "image/svg+xml").documentElement);
  const svg = document.importNode(await name, true);
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", "Ukiwa");
  return svg;
};

/** `app` has the state and refresh(); `end` is called with the page to go on with. */
export default function introduction(main, app, end) {
  const hosted = app.state.hosted;
  let step = 1, computer = null, said = "", slow = false, listening = null, tapped = null, won = null, before = null, looksOpen = false;
  let look, late;
  // With the overlay, which opens beside this; without one the words are tapped here.
  const strip = () => !!computer?.overlay;
  const ready = hosted ? Promise.resolve() : api("computer/intro", { on: true }).catch(() => {}).then(() => api("computer")).then(facts => { computer = facts; }, () => {});

  const set = async changes => {
    try {
      await api("settings", changes, "PATCH");
      await app.refresh();
      return true;
    } catch (e) { toast(e.message); return false; }
  };

  function go(to) {
    step = to;
    looksOpen = false;
    clearInterval(look);
    clearTimeout(late);
    listening?.();
    listening = null;
    draw();
    scrollTo(0, 0);
    main.querySelector("h1, .trying")?.focus({ preventScroll: true });
    if (to === 3) begin();
  }

  // The third screen waits for the strip, and for the word in the store.
  async function begin() {
    await ready;
    before ??= new Set((await api("words?limit=1000").catch(() => ({ words: [] }))).words.map(w => w.id));
    if (step !== 3 || won) return;
    draw();
    if (!strip()) return;
    const press = () => {
      clearTimeout(late);
      slow = false;
      late = setTimeout(() => { slow = true; if (["", "ready"].includes(said)) draw(); }, PATIENCE);
    };
    press();
    look = setInterval(async () => {
      const now = (await api("computer/intro").catch(() => ({ step: said }))).step;
      if (now === said || step !== 3 || won) return;
      said = now;
      if (now === "closed") press();
      draw();
    }, 400);
  }

  // Something was saved: perhaps the first word.
  async function refresh() {
    if (step !== 3 || won || !before) return;
    const { words } = await api("words?sort=new&limit=1");
    if (!words[0] || before.has(words[0].id)) return;
    const known = LINE.find(w => String(w[3]) === words[0].id);
    won = { word: words[0].word, kana: words[0].kana, meaning: known ? t(known[4]) : words[0].meaning.split(";")[0] };
    clearInterval(look);
    clearTimeout(late);
    if (strip()) api("computer/intro", { on: false }).catch(() => {});
    draw();
    main.querySelector(".intro-foot button")?.focus({ preventScroll: true });
  }

  async function leave(page) {
    // Nobody who skips it is left without help.
    if (!app.state.level && !await set({ level: "beginner" })) return;
    stop();
    end(page);
  }
  function stop() {
    clearInterval(look);
    clearTimeout(late);
    listening?.();
    if (!hosted && !won) api("computer/intro", { on: false }).catch(() => {});
  }

  /* What is on the screen */

  const title = (jp, text) => [el("h1", { tabindex: -1 }, ja(jp)), el("p", { class: "in" }, text)];
  // The Japanese in the button, and what it means under it, as under a picture.
  const big = (jp, text, run) => el("div", { class: "captioned" }, el("button", { type: "button", class: "primary", "aria-label": text, title: text, onclick: run }, ja(jp)), el("small", { "aria-hidden": "true" }, text));
  const looks = () => el("div", { class: "looks-small" }, looksChoice(app.state, async changes => {
    const at = [...main.querySelectorAll(".looks-small button")].indexOf(document.activeElement);
    app.dress({ ...app.state, ...changes });
    await set(changes);
    draw();
    main.querySelectorAll(".looks-small button")[at]?.focus({ preventScroll: true });
  }, true));

  function top() {
    const swatch = el("button", { type: "button", class: "round", "aria-expanded": String(looksOpen), "aria-label": t("Theme"), title: t("Theme"), onclick: () => { looksOpen = !looksOpen; draw(); main.querySelector(".intro-top .round[aria-expanded]")?.focus(); } },
      el("span", { class: "swatch", "data-look": app.state.theme, "aria-hidden": "true" }));
    return el("header", { class: "intro-top" },
      el("div", {}, step > 1 ? iconButton("back", t("Back"), { onclick: () => { won = null; said = ""; before = null; go(step - 1); } }) : null),
      el("p", { class: "dots-at", role: "img", "aria-label": t("Step {n} of {of}", { n: step, of: 3 }) }, [1, 2, 3].map(n => el("i", { class: n === step ? "on" : "" }))),
      el("div", {}, step > 1 ? swatch : null, el("button", { type: "button", class: "quiet", onclick: () => leave("practice") }, t("Skip")), step > 1 && looksOpen ? looks() : null));
  }

  function arrival(body, foot) {
    const logo = el("div", { class: "mark" });
    mark().then(svg => logo.replaceChildren(svg), () => {});
    body.append(logo, ...title("日本語で遊ぼう", t("Play in Japanese")),
      el("p", { class: "soft sub" }, hosted ? t("Save words on the computer, and review them here.") : t("Press a key over any game, site, manga or video, and the line opens with its reading, meaning and sound.")), looks());
    foot.append(big("はじめる", t("Start"), () => go(2)));
  }

  function help(body, foot) {
    body.append(...title("ヒントはどのくらい？", t("How much help do you want?")), levelChoice(app.state.level, async level => { if (await set({ level })) go(3); }));
    foot.append(el("p", { class: "soft" }, t("You can change this in Settings.")));
  }

  function press(body, foot) {
    const at = said === "line" ? 1 : said === "word" ? 2 : 0;
    const fn = MAC && /F\d+$/.test(computer.overlay.key) ? "Fn+" : "", unbound = computer.overlay.listens === "unbound";
    const one = (n, jp, text) => el("li", { class: n < at ? "done" : n === at ? "now" : "", "aria-current": n === at ? "step" : false }, el("i", {}, n < at ? icon("done") : n + 1), el("span", {}, pair(jp, text)));
    const other = (text, first) => el("button", { type: "button", class: first ? "primary" : "", onclick: choose }, text);
    const note = (text, ...more) => el("div", { class: "notice", role: "status" }, el("span", {}, text), ...more);
    body.append(
      el("div", { class: "trying", tabindex: -1 }, listening ? el("p", { class: "waiting", role: "status" }, t("Press the new keys… (Esc cancels)")) : unbound || !computer.overlay.key ? null : keycaps(fn + computer.overlay.key, "large"),
        listening ? null : el("div", { class: "press" }, el("h1", {}, ja("押してみよう")), el("p", { class: "in" }, t("Press it to read this line")))),
      el("div", { class: "gamebox" }, el("p", { class: "say", lang: "ja" }, TEXT)),
      unbound ? note(t("In your system's keyboard settings, bind the command “yomibento toggle” to a key."))
        : said === "taken" ? note(t("Another program already uses this shortcut."), other(t("Another shortcut"), true))
          : said === "nothing" ? note(t("It did not find the line. Keep this window in front and press again."))
            : slow && !at ? note(fn ? t("Nothing happened? Another program may have this shortcut.") : t("Nothing happened? On a laptop, try Fn + {keys}.", { keys: computer.overlay.key.replaceAll("+", " + ") }), other(t("Another shortcut")))
              : el("ol", { class: "todo" }, one(0, "押す", t("Press")), one(1, "勇者", t("Click")), one(2, "保存", t("Save"))));
    if (!at && !listening && !unbound && said !== "taken" && !slow) foot.append(el("button", { type: "button", class: "quiet", onclick: choose }, t("Another shortcut")));
  }

  function choose() {
    listening = catchKeys(computer.overlay.key, async keys => {
      listening = null;
      if (keys && keys !== computer.overlay.key) {
        const asked = await api("computer", { key: keys }, "PATCH").catch(e => toast(e.message));
        if (asked) {
          computer = asked;
          if (!asked.done) toast(t("Another program already uses {keys}.", { keys: keys.replaceAll("+", " + ") }));
          // The overlay says anew whether it works.
          await api("computer/intro", { on: true }).catch(() => {});
          said = "";
          slow = false;
        }
      }
      draw();
    });
    draw();
  }

  // Where there is no strip, a word of the line is tapped here.
  function tap(body) {
    const tile = w => w.length < 4 ? el("span", w.length > 1 ? { class: "tile still", "data-kind": w[2] } : { class: "plain" }, w[0])
      : el("button", { type: "button", class: "tile", "data-kind": w[2], "aria-expanded": String(tapped === w), onclick: () => { tapped = tapped === w ? null : w; draw(); } }, ruby(w[0], w[1]));
    const word = tapped && [tapped[5] || tapped[0], tapped[6] || tapped[1]];
    body.append(...title("言葉をタップ", t("Tap a word")), el("p", { class: "soft sub" }, t("This is a line from a game.")),
      el("div", { class: "lines-page one-line" }, el("p", { class: "line tiles", lang: "ja" }, LINE.map(tile)),
        tapped && el("div", { class: "line-word", "data-kind": tapped[2] },
          el("div", { class: "card-word" }, ruby(...word, "headword"), speakButton(word[1])),
          el("p", {}, t(tapped[4])),
          saveButton(t("Save {word}", { word: word[0] }), { class: "primary", onclick: async e => {
            e.currentTarget.disabled = true;
            try { await api("words", { entry: tapped[3], word: word[0], kana: word[1], sentence: TEXT, translation: TRANSLATION }); await refresh(); } catch (x) { toast(x.message); draw(); }
          } }))));
  }

  function first(body, foot) {
    const beginner = app.state.level === "beginner";
    body.append(el("div", { class: "won" }, ruby(won.word, won.kana, "headword"), el("span", {}, won.meaning)), ...title("はじめての言葉！", t("Your first word")),
      el("p", { class: "soft sub" }, hosted ? t("It comes back just before you forget it. Words you save on the computer arrive here too.") : t("It is in Ukiwa Study now, and comes back just before you forget it.")));
    foot.append(beginner ? big("かなを習う", t("Learn the letters"), () => leave("kana")) : big("練習する", t("Practise"), () => leave("practice")));
  }

  function draw() {
    const body = el("div", { class: "intro-body" }), foot = el("footer", { class: "intro-foot" });
    if (step === 1) arrival(body, foot);
    else if (step === 2) help(body, foot);
    else if (won) first(body, foot);
    else if (hosted || computer && !strip()) tap(body);
    else if (computer) press(body, foot);
    main.replaceChildren(el("div", { class: "intro" }, top(), body, foot));
  }

  draw();
  return { redraw: draw, refresh, leave: stop, keys(e) { if (e.key === "Escape" && looksOpen) { looksOpen = false; draw(); } } };
}
