// Kana practice and the chart, drawn on manuscript paper squares.
import { api, art, el, heading, ja, locale, maru, memory, msg, pair, pronounce, segmented, speakButton, t, toast } from "./common.js";
import { hiragana, katakana } from "./kana-input.js";
import { Order } from "./kana-order.js";

const split = text => text.split(" ");
// Each row has five places (a i u e o); "-" is an empty one.
const GROUPS = [
  { id: "basic", title: msg("Basic"), jp: "清音", rows: [
    ["a", "あ a い i う u え e お o"], ["ka", "か ka き ki く ku け ke こ ko"], ["sa", "さ sa し shi す su せ se そ so"],
    ["ta", "た ta ち chi つ tsu て te と to"], ["na", "な na に ni ぬ nu ね ne の no"], ["ha", "は ha ひ hi ふ fu へ he ほ ho"],
    ["ma", "ま ma み mi む mu め me も mo"], ["ya", "や ya - ゆ yu - よ yo"], ["ra", "ら ra り ri る ru れ re ろ ro"],
    ["wa", "わ wa - - - を wo"], ["n", "ん n - - - -"]] },
  { id: "marked", title: msg("With marks"), jp: "濁音", rows: [
    ["ga", "が ga ぎ gi ぐ gu げ ge ご go"], ["za", "ざ za じ ji ず zu ぜ ze ぞ zo"], ["da", "だ da ぢ ji づ zu で de ど do"],
    ["ba", "ば ba び bi ぶ bu べ be ぼ bo"], ["pa", "ぱ pa ぴ pi ぷ pu ぺ pe ぽ po"]] },
  { id: "combined", title: msg("Combined"), jp: "拗音", rows: [..."きしちにひみりぎじびぴ"].map((c, i) => {
    const r = split("ky sh ch ny hy my ry gy j by py")[i];
    return [r + "a", ["ゃ", "ゅ", "ょ"].map((s, j) => `${c}${s} ${r}${"auo"[j]}`).join(" ")];
  }) },
];
// Each cell of a row: [kana, romaji] or null.
for (const group of GROUPS) group.rows = group.rows.map(([name, text]) => {
  const parts = split(text), cells = [];
  while (parts.length) {
    const c = parts.shift();
    cells.push(c === "-" ? null : [c, parts.shift()]);
  }
  return { name, cells };
});
const ALSO = { し: "si", ち: "ti", つ: "tu", ふ: "hu", じ: "zi", ぢ: "di", づ: "du",
  しゃ: "sya", しゅ: "syu", しょ: "syo", ちゃ: "tya", ちゅ: "tyu", ちょ: "tyo", じゃ: "zya", じゅ: "zyu", じょ: "zyo" };
// Right as well: を sounds like o, and nn is how one types ん.
const SAME = { を: "o", ん: "nn" };
const BASE = {
  が: "か", ぎ: "き", ぐ: "く", げ: "け", ご: "こ", ざ: "さ", じ: "し", ず: "す", ぜ: "せ", ぞ: "そ",
  だ: "た", ぢ: "ち", づ: "つ", で: "て", ど: "と", ば: "は", び: "ひ", ぶ: "ふ", べ: "へ", ぼ: "ほ",
  ぱ: "は", ぴ: "ひ", ぷ: "ふ", ぺ: "へ", ぽ: "ほ",
};
const LEARNED = 3;
let cache = null;

// Drawings to remember each kana by, and example words: [dictionary id or 0, kana, kanji, English, Portuguese].
async function load() {
  const read = async (name, none) => { try { return await (await fetch(name)).json(); } catch { return none; } };
  return cache ||= { hints: await read("/kana-hints.json", {}), words: await read("/kana-words.json", []) };
}

// きゃく is きゃ and く: it is no example of き or や.
const parts = word => word.match(/.[ゃゅょャュョ]|./g);
const highlight = (word, target) => parts(word).map(p => p === target ? el("mark", {}, p) : p);

export default async function kana(box, app) {
  let stats = await api("kana");
  const { hints, words } = await load();
  const orders = { hiragana: new Order(), katakana: new Order() };
  let script = memory.get("kana-script") || "hiragana", last = "", timer, showChart = false;
  let rows;
  try { rows = new Set(JSON.parse(memory.get("kana-rows"))); } catch { rows = new Set(); }
  if (!rows.size) rows = new Set(GROUPS[0].rows.map(r => r.name));
  const shape = c => script === "katakana" ? katakana(c) : c;
  const seen = () => { try { return JSON.parse(memory.get("kana-seen")) || {}; } catch { return {}; } };
  const learned = c => (stats[shape(c)]?.streak || 0) >= LEARNED;
  const chosen = () => GROUPS.flatMap(g => g.rows).filter(r => rows.has(r.name)).flatMap(r => r.cells).filter(Boolean);

  const page = el("div", { class: "kana-page" });
  const quiz = el("section", { class: "quiz", "aria-label": t("Practice") });
  const chart = el("section", { class: "chart-view", "aria-label": t("Chart") });

  function toggle(names, on) {
    const before = [...rows].sort().join(",");
    for (const name of names) on ? rows.add(name) : rows.delete(name);
    if (!rows.size) rows.add(names.length === 1 ? names[0] : "a");
    const after = [...rows].sort().join(",");
    if (after === before) { drawChart(); return; }
    memory.set("kana-rows", JSON.stringify([...rows]));
    drawChart();
    if (!chosen().some(([c]) => c === last)) ask();
  }

  function setMode(openChart) {
    showChart = openChart;
    if (showChart) {
      drawChart();
      page.replaceChildren(chart);
    } else {
      page.replaceChildren(quiz);
      ask(true);
    }
  }

  // The words with this kana, those shown long ago or never first. Among these the easy ones: short, their other kana learned.
  function examples(c) {
    const shown = shape(c), other = script === "katakana" ? hiragana(c) : katakana(c);
    let all = words.filter(w => parts(w[1]).includes(shown));
    if (all.length < 2) all = [...all, ...words.filter(w => parts(w[1]).includes(other))]; // some are hardly used in one script
    const before = seen()[shown] || [];
    const hard = w => parts(w[1]).filter(p => (stats[p]?.streak || 0) < LEARNED).join("").length;
    const order = new Map(all.map(w => [w, (before.includes(w[1]) ? 100 + before.indexOf(w[1]) : 0) + hard(w) / 2 + Math.random() * 3]));
    return all.sort((a, b) => order.get(a) - order.get(b)).map(w => [w, parts(w[1]).includes(shown) ? shown : other]);
  }

  // One word with the kana that is asked, another one each time the hint opens, and arrows to the others.
  function wordCard(c) {
    const all = examples(c), pt = locale() === "pt-BR", card = el("section", { class: "kana-word", "aria-label": t("A word with this kana") });
    if (!all.length) return null;
    let at = 0;
    const turn = by => {
      at = (at + by + all.length) % all.length;
      show();
    };
    const arrow = (sign, label, by) => el("button", { type: "button", class: "quiet", "aria-label": label, title: label, onclick: () => turn(by) }, sign);
    const body = el("div", { class: "word-body", "aria-live": "polite" }), tools = el("div", { class: "word-tools" });
    function show() {
      const [[id, kana, kanji, english, portuguese], target] = all[at], before = seen(), key = shape(c);
      memory.set("kana-seen", JSON.stringify({ ...before, [key]: [...(before[key] || []).filter(w => w !== kana), kana] }));
      body.replaceChildren(
        el("p", {}, el("span", { lang: "ja", class: "word-ja" }, ...highlight(kana, target)), kanji ? el("span", { lang: "ja", class: "soft" }, kanji) : null),
        el("p", { class: "soft" }, pt ? portuguese : english));
      tools.replaceChildren(speakButton(kana, t("Listen")), ...(id ? [keep(id, kanji || kana, kana)] : []));
    }
    card.append(...(all.length > 1 ? [arrow("‹", t("Previous word"), -1)] : [el("span")]), body, ...(all.length > 1 ? [arrow("›", t("Next word"), 1)] : [el("span")]), tools);
    show();
    return card;
  }

  function keep(id, word, kana) {
    const button = el("button", { type: "button", "aria-label": t("Save {word}", { word }), disabled: true, onclick: async () => {
      button.disabled = true;
      try {
        await api("words", { entry: id, word, kana });
        done();
        toast(t("Saved {word}", { word }));
        app.refresh();
      } catch (e) { button.disabled = false; toast(e.message); }
    } }, t("Save"));
    const done = () => {
      button.disabled = true;
      button.textContent = "✓";
      button.setAttribute("aria-label", t("Saved {word}", { word }));
    };
    api("entry/" + id).then(e => e.saved ? done() : button.disabled = false, () => button.remove());
    return button;
  }

  function buildHint(c) {
    const shown = shape(c), pt = locale() === "pt-BR", info = hints[shown], base = BASE[c];
    const tip = info ? [pt ? info.pt : info.en]
      : c.length === 2 ? [t("Combines {first} with a small {second} into one blended syllable.", { first: shape(c[0]), second: shape(c[1]) })]
        : base ? ["ぱぴぷぺぽ".includes(c)
          ? t("From {base} with the small circle (゜), turning the sound into a crisp p.", { base: shape(base) })
          : t("From {base} with two dashes (゛), giving it a voiced sound.", { base: shape(base) }),
        hints[shape(base)] && `${shape(base)}: ${pt ? hints[shape(base)].pt : hints[shape(base)].en}`]
          : [t("Listen to the sound to connect it with the shape.")];
    return el("div", { class: "kana-hint" },
      el("p", { class: "hint-tip" }, tip[0]),
      tip[1] ? el("p", { class: "soft small" }, tip[1]) : null,
      wordCard(c));
  }

  function drawChart() {
    const cell = item => {
      if (!item) return el("td");
      const [c, romaji] = item, s = stats[shape(c)];
      const streak = s?.streak || 0;
      const state = !s ? "" : streak >= LEARNED ? "learned" : streak ? `step-${streak}` : "missed";
      const title = s ? t("{right} right, {wrong} wrong", { right: s.right, wrong: s.wrong }) : t("Not practised yet");
      const dots = streak > 0 && streak < LEARNED
        ? el("span", { class: "dots", "aria-hidden": "true" }, Array.from({ length: LEARNED }, (_, i) => el("i", { class: i < streak ? "on" : "" })))
        : null;
      return el("td", { class: "genko " + state, title, onclick: e => pronounce(c, e.currentTarget) }, ja(shape(c)), el("small", {}, romaji), dots, state === "learned" ? maru() : null,
        el("span", { class: "sr" }, state === "learned" ? t("learned") : state === "missed" ? t("missed last time") : streak ? t("{n} of {of} in a row", { n: streak, of: LEARNED }) : ""));
    };
    chart.replaceChildren(
      el("div", { class: "kana-bar" },
        el("button", { type: "button", class: "primary", onclick: () => setMode(false) }, "← ", t("Back to practice")),
        el("p", { class: "legend soft" }, el("span", {}, el("i", { class: "learned" }), t("{n} right in a row", { n: LEARNED })),
          el("span", {}, el("i", { class: "missed" }), t("missed last time")), el("span", {}, t("Tick the rows to practise.")))),
      el("div", { class: "chart" }, ...GROUPS.map(g => {
        const names = g.rows.map(r => r.name), all = names.every(n => rows.has(n));
        const got = g.rows.flatMap(r => r.cells).filter(x => x && learned(x[0])).length, of = g.rows.flatMap(r => r.cells).filter(Boolean).length;
        return el("div", { class: "group " + g.id },
          el("div", { class: "group-head" },
            el("label", { class: "check" }, el("input", { type: "checkbox", checked: all, onchange: e => toggle(names, e.target.checked) }),
              el("h2", {}, pair(g.jp, t(g.title)))),
            el("span", { class: "soft" }, t("{got} of {of} learned", { got, of }))),
          el("table", {}, el("tbody", {}, g.rows.map(r => el("tr", {},
            el("th", { scope: "row" }, el("label", { class: "check" }, el("input", { type: "checkbox", checked: rows.has(r.name), "aria-label": t("Practise the {row} row", { row: r.name }), onchange: e => toggle([r.name], e.target.checked) }), r.name)),
            r.cells.map(cell))))));
      })));
  }

  function ask(keepCurrent = false) {
    clearTimeout(timer);
    const all = chosen();
    const got = all.filter(x => learned(x[0])).length;
    let picked = keepCurrent && last ? all.find(x => x[0] === last) : null;
    if (!picked) {
      const next = orders[script].pick(all.map(x => shape(x[0])), stats, k => (stats[k]?.streak || 0) >= LEARNED);
      picked = all.find(x => shape(x[0]) === next);
    }
    const [c, romaji] = picked;
    last = c;
    const hintBox = el("div", { class: "hint-slot" });
    // The answer stays in the box one types in, and the next kana waits for who looks at the words.
    hintBox.addEventListener("mousedown", e => e.preventDefault());
    hintBox.addEventListener("click", () => clearTimeout(timer));
    let hintOpen = false;
    const hintBtn = el("button", { type: "button", class: "hint-btn", "aria-expanded": "false", "aria-label": t("Hint"), title: t("Hint"), onclick: () => {
      hintOpen = !hintOpen;
      hintBtn.setAttribute("aria-expanded", String(hintOpen));
      hintBox.replaceChildren(hintOpen ? buildHint(c) : "");
      // Scrolls only in a window too short for it.
      hintBox.firstElementChild?.scrollIntoView({ block: "nearest" });
    } }, "?");
    const square = el("div", { class: "genko big" + (c.length > 1 ? " two" : "") },
      ja(shape(c)),
      el("div", { class: "card-tools" }, hintBtn, speakButton(c, t("Listen"))));
    const input = el("input", { id: "romaji", autocomplete: "off", autocapitalize: "off", spellcheck: "false", placeholder: "romaji" });
    const result = el("p", { class: "soft result", role: "status" }, t("Type how it reads, then press Enter."));
    const button = el("button", { class: "primary" }, t("Check"));
    let answered = false;
    const scene = art("kana");
    const react = to => { scene.src = `art/face-${to}.svg`; };
    const bar = el("div", { class: "kana-bar" },
      el("span", { class: "kana-progress soft" }, t("{got} of {of} learned", { got, of: all.length })),
      el("button", { type: "button", onclick: () => setMode(true) }, pair("表", t("Chart & rows"))));
    quiz.replaceChildren(bar, scene, square, el("form", { onsubmit: async e => {
      e.preventDefault();
      if (answered) return ask();
      const typed = input.value.trim().toLowerCase();
      if (!typed) return;
      // Neither right nor wrong: si is し in another system, but it does not sound like that.
      if (typed === ALSO[c]) {
        result.className = "result";
        result.textContent = t("“{typed}” is another way to write it. Type it the way it sounds.", { typed });
        return input.select();
      }
      answered = true;
      input.readOnly = true;
      button.textContent = t("Next");
      const right = typed === romaji || typed === SAME[c];
      result.className = right ? "result" : "result error";
      react(right ? "joy" : "oops");
      if (right) {
        square.classList.add("right");
        square.append(maru("big"));
        const nextStreak = (stats[shape(c)]?.streak || 0) + 1;
        result.textContent = nextStreak >= LEARNED
          ? t("正解 Right: {romaji} · learned!", { romaji })
          : t("正解 Right: {romaji} ({n} of {of})", { romaji, n: nextStreak, of: LEARNED });
        timer = setTimeout(() => quiz.isConnected && !showChart && ask(), 900);
      } else {
        square.classList.add("wrong");
        square.append(el("span", { class: "correction" }, romaji));
        result.textContent = t("Not {typed}. It is {romaji}.", { typed, romaji });
      }
      try {
        orders[script].answered(shape(c), right ? (stats[shape(c)]?.streak || 0) + 1 : 0);
        stats[shape(c)] = await api("kana", { char: shape(c), right });
        const nowGot = chosen().filter(x => learned(x[0])).length;
        bar.firstChild.textContent = t("{got} of {of} learned", { got: nowGot, of: all.length });
      } catch (x) { toast(x.message); }
    } }, el("label", { class: "sr", for: "romaji" }, t("Type this kana in romaji")), input, button), result, hintBox);
    if (!showChart) input.focus({ preventScroll: true });
  }

  box.replaceChildren(
    heading("かな", t("Kana"), segmented(t("Script"), [["hiragana", pair("ひらがな", t("Hiragana"))], ["katakana", pair("カタカナ", t("Katakana"))]], script, v => {
      script = v;
      memory.set("kana-script", v);
      if (showChart) drawChart(); else ask(true);
    })),
    page);
  setMode(false);
  return {
    leave: () => clearTimeout(timer),
    async refresh() {
      const now = await api("kana");
      if (JSON.stringify(now) === JSON.stringify(stats)) return;
      stats = now;
      if (showChart) {
        const boxes = () => [...chart.querySelectorAll("input")], focused = boxes().indexOf(document.activeElement);
        drawChart();
        boxes()[focused]?.focus({ preventScroll: true });
      }
    },
  };
}
