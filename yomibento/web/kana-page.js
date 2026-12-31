// Kana practice and the chart, drawn on manuscript paper squares.
import { api, art, el, heading, ja, locale, maru, memory, msg, pair, pronounce, segmented, speakButton, t, toast } from "./common.js";
import { katakana } from "./kana-input.js";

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
const ALSO = { し: "si", ち: "ti", つ: "tu", ふ: "hu", じ: "zi", ぢ: "di", づ: "du", を: "o", ん: "nn",
  しゃ: "sya", しゅ: "syu", しょ: "syo", ちゃ: "tya", ちゅ: "tyu", ちょ: "tyo", じゃ: "zya", じゅ: "zyu", じょ: "zyo" };
const BASE = {
  が: "か", ぎ: "き", ぐ: "く", げ: "け", ご: "こ", ざ: "さ", じ: "し", ず: "す", ぜ: "せ", ぞ: "そ",
  だ: "た", ぢ: "ち", づ: "つ", で: "て", ど: "と", ば: "は", び: "ひ", ぶ: "ふ", べ: "へ", ぼ: "ほ",
  ぱ: "は", ぴ: "ひ", ぷ: "ふ", ぺ: "へ", ぽ: "ほ",
};
const LEARNED = 3;
let hintsCache = null;

async function loadHints() {
  if (hintsCache) return hintsCache;
  try { hintsCache = await (await fetch("/kana-hints.json")).json(); } catch { hintsCache = {}; }
  return hintsCache;
}

function highlight(word, target) {
  const i = word.indexOf(target);
  if (i < 0) return [word];
  return [word.slice(0, i), el("mark", {}, target), word.slice(i + target.length)];
}

export default async function kana(box, app) {
  let stats = await api("kana");
  const hints = await loadHints();
  let script = memory.get("kana-script") || "hiragana", last = "", timer, showChart = false;
  let rows;
  try { rows = new Set(JSON.parse(memory.get("kana-rows"))); } catch { rows = new Set(); }
  if (!rows.size) rows = new Set(GROUPS[0].rows.map(r => r.name));
  const shape = c => script === "katakana" ? katakana(c) : c;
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

  function buildHint(c) {
    const shown = shape(c), pt = locale() === "pt-BR";
    const info = hints[shown];
    if (info) {
      return el("div", { class: "kana-hint" },
        el("p", { class: "hint-tip" }, pt ? info.pt : info.en),
        info.word ? el("div", { class: "hint-word" },
          speakButton(info.word, t("Listen")),
          el("span", { lang: "ja", class: "hint-ja" }, ...highlight(info.word, shown)),
          el("span", { class: "soft" }, pt ? info.w_pt : info.w_en)) : null);
    }
    if (c.length === 2) {
      const first = shape(c[0]), second = shape(c[1]);
      return el("div", { class: "kana-hint" },
        el("p", { class: "hint-tip" }, t("Combines {first} with a small {second} into one blended syllable.", { first, second })));
    }
    const base = BASE[c];
    if (base) {
      const baseShown = shape(base), baseInfo = hints[baseShown];
      const handaku = "ぱぴぷぺぽ".includes(c);
      return el("div", { class: "kana-hint" },
        el("p", { class: "hint-tip" }, handaku
          ? t("From {base} with the small circle (゜), turning the sound into a crisp p.", { base: baseShown })
          : t("From {base} with two dashes (゛), giving it a voiced sound.", { base: baseShown })),
        baseInfo ? el("p", { class: "soft small" }, `${baseShown}: ${pt ? baseInfo.pt : baseInfo.en}`) : null);
    }
    return el("div", { class: "kana-hint" }, el("p", { class: "hint-tip" }, t("Listen to the sound to connect it with the shape.")));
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
      // Five new ones at a time, with learned ones mixed in now and then.
      const fresh = all.filter(x => !learned(x[0])).slice(0, 5), old = all.filter(x => learned(x[0]));
      let pool = fresh.length && (!old.length || Math.random() < 0.75) ? fresh : old;
      if (pool.length > 1) pool = pool.filter(x => x[0] !== last);
      picked = pool[Math.floor(Math.random() * pool.length)];
    }
    const [c, romaji] = picked;
    last = c;
    const hintBox = el("div", { class: "hint-slot" });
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
      answered = true;
      input.readOnly = true;
      button.textContent = t("Next");
      const right = typed === romaji || typed === ALSO[c];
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
