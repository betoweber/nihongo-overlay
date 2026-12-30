// Today's review: one word at a time, answered with the keyboard or by touch.
import { api, art, el, heading, ja, locale, maru, msg, number, origin, pair, plural, pronounce, ruby, speakButton, t, toast } from "./common.js";

const GRADES = [[msg("Forgot"), "忘れた"], [msg("Hard"), "難しい"], [msg("Good"), "できた"], [msg("Easy"), "簡単"]];

// The sentence the word was saved from, with the word marked.
function context(w) {
  if (!w.sentence) return null;
  const text = w.sentence.replaceAll("\n", " ");
  const form = [w.word, w.kana, w.word.slice(0, -1)].find(f => f && f.length > (f === w.word ? 0 : 1) && text.includes(f));
  const at = form ? text.indexOf(form) : -1;
  return el("p", { class: "context", lang: "ja" }, at < 0 ? text : [text.slice(0, at), el("mark", {}, form), text.slice(at + form.length)]);
}

// A little shower for a finished sitting.
function confetti() {
  return el("div", { class: "confetti", "aria-hidden": "true" }, Array.from({ length: 28 }, (_, i) => {
    const piece = el("i");
    const at = { x: `${(i * 37 + 4) % 98}%`, y: `${4 + (i * 53) % 46}%`, turn: `${(i * 67) % 120 - 60}deg`, wait: `${(i % 7) * 40}ms` };
    for (const [name, value] of Object.entries(at)) piece.style.setProperty("--" + name, value);
    return piece;
  }));
}

// How long until a word comes back: "10 min", "3 d", "2 mo".
function until(when) {
  const seconds = (Date.parse(when) - Date.now()) / 1000;
  const units = [[31557600, "yr", "year"], [2629800, "mo", "month"], [86400, "d", "day"], [3600, "h", "hour"], [60, "min", "minute"]];
  const [size, short, unit] = units.find(([s]) => seconds >= s * 0.9) || units.at(-1);
  const n = Math.max(1, Math.round(seconds / size));
  // English keeps its own short forms; other languages have theirs built in.
  return locale() === "en" ? `${n} ${short}` : new Intl.NumberFormat(locale(), { style: "unit", unit, unitDisplay: "short" }).format(n);
}

export default async function practice(box, app) {
  let { total, words: queue } = await api("due");
  let waiting = total - queue.length; // due, but not fetched yet
  const past = []; // answers of this sitting
  let last = null; // the answer that can still be undone
  const stage = el("div", { class: "stage" }), side = el("aside", { class: "today" });
  box.replaceChildren(heading("練習", t("Practice")), el("div", { class: "practice" }, stage, side));
  let revealed = false, busy = false, stale = false;

  function today() {
    const p = app.state.progress;
    if (!p.words && !past.length) return side.replaceChildren();
    const stat = (n, jp, label) => el("div", {}, el("dt", {}, pair(jp, label)), el("dd", {}, number(n || 0)));
    const streak = stat(p.streak, "連続", p.streak === 1 ? t("day in a row") : t("days in a row"));
    streak.className = "streak";
    if (p.streak) streak.append(art("streak"));
    side.replaceChildren(
      el("h2", {}, pair("今日", t("Today"))),
      el("dl", { class: "figures" }, stat(queue.length + waiting, "復習", t("to review")), stat(past.length, "回答", t("answered")), streak),
      el("dl", { class: "figures" }, stat(p.words, "単語", t("words kept")), stat(p.strong, "記憶", t("remembered 3 weeks+")), stat(p.known, "習得", t("marked known"))),
      past.length ? el("div", { class: "sitting" }, el("h3", {}, t("This sitting")), el("ol", {}, past.slice(-12).reverse().map(a =>
        el("li", { class: a.grade === 1 ? "missed" : "" }, el("a", { href: "#words/" + encodeURIComponent(a.word.id), lang: "ja" }, a.word.word), el("span", {}, t(GRADES[a.grade - 1][0])))))) : "");
  }

  function finished() {
    const p = app.state.progress, total = past.length;
    const first = new Set(), missed = new Set();
    for (const a of past) if (!first.has(a.word.id)) { first.add(a.word.id); if (a.grade === 1) missed.add(a.word.id); }
    const link = (href, text, primary) => el("a", { class: "button" + (primary ? " primary" : ""), href }, text);
    stage.replaceChildren(el("div", { class: "finish" },
      total ? confetti() : null,
      el("div", { class: "cheer" }, art(total ? "review-done" : p.words ? "nothing-due" : "words-empty"), total ? el("div", { class: "seal" }, maru("big"), el("span", { lang: "ja" }, "済")) : null),
      el("h2", { lang: "ja" }, total ? "よくできました" : p.words ? "今日はここまで" : "はじめましょう"),
      el("p", { class: "lead" }, total ? plural(first.size, "Done. {n} word reviewed, {right} right first time.", "Done. {n} words reviewed, {right} right first time.", { right: number(first.size - missed.size) })
        : p.words ? t("Nothing is due right now.") : t("There are no words here yet.")),
      el("p", { class: "soft" }, p.words ? t("Each word comes back shortly before you would forget it. Add new ones while you wait.")
        : app.state.hosted ? t("Add a word here, or save words on your computer and they will arrive.") : t("Add a word here, or save one from the overlay while you play. Saved words show up here to practise.")),
      el("div", { class: "actions" }, link("#add", t("Add a word"), true), app.kana() && link("#kana", t("Practise kana")), p.words > 0 && link("#words", t("Look through your words")), total > 0 && last && el("button", { onclick: undo }, t("Undo last answer")))));
  }

  // `after` is the answer just given: the mascot takes it in before wondering about the next word.
  function card(after) {
    revealed = false;
    const w = queue[0];
    today();
    if (!w) return finished();
    const answer = el("div", { class: "answer", "aria-live": "polite" });
    const actions = el("div", { class: "actions" }, el("button", { class: "primary show", onclick: () => reveal() }, t("Show answer"), " ", el("kbd", {}, t("Space"))));
    const sentence = context(w);
    const all = past.length + queue.length + waiting;
    stage.replaceChildren(el("div", { class: "review" },
      el("div", { class: "review-top" },
        el("progress", { max: all, value: past.length, "aria-label": t("Progress") }),
        el("span", { class: "soft" }, t("{n} left", { n: number(queue.length + waiting) })),
        el("button", { class: "quiet", onclick: undo, disabled: !last, title: t("Undo the last answer (U or Ctrl+Z)") }, t("Undo"))),
      el("div", { class: "card-box" }, art(after === 1 ? "peek-oops" : after >= 3 ? "peek-joy" : "peek-think", "peek"), el("div", { class: "face" },
        el("div", { class: "prompt" + (w.word.length > 8 ? " long" : "") }, ja(w.word, "headword")),
        sentence,
        el("p", { class: "soft question" }, t("Try to remember: how is it read, and what does it mean?")),
        answer)),
      actions));
    stage.querySelector("button.show").focus({ preventScroll: true });
    const peek = stage.querySelector(".peek");
    if (after) setTimeout(() => revealed || (peek.src = "art/peek-think.svg"), 1400);
  }

  function reveal() {
    const w = queue[0];
    if (!w || revealed) return;
    revealed = true;
    stage.querySelector(".question").remove();
    stage.querySelector(".peek").src = "art/peek-happy.svg";
    stage.querySelector(".prompt .headword").replaceWith(ruby(w.word, w.kana, "headword"));
    stage.querySelector(".answer").append(
      el("div", { class: "answer-hear" }, speakButton(w.kana || w.word, t("Listen")), app.romaji() && w.romaji ? el("p", { class: "romaji" }, w.romaji) : ""),
      el("p", { class: "meaning" }, w.meaning),
      w.sentence && w.translation ? el("p", { class: "soft translation" }, w.translation, el("span", { class: "origin" }, origin(w))) : "",
      w.note ? el("p", { class: "note" }, w.note) : "");
    stage.querySelector(".review > .actions").replaceChildren(el("p", { class: "soft small asked" }, t("Did you remember? The time says when the word comes back.")), el("div", { class: "grades" }, GRADES.map(([text, jp], i) =>
      el("button", { class: i === 0 ? "again" : "", onclick: () => grade(i + 1) },
        el("span", { lang: "ja" }, jp), el("span", {}, t(text)),
        el("span", { class: "when" }, w.next ? until(w.next[i]) : ""), el("kbd", {}, String(i + 1))))));
    stage.querySelector(".grades button:nth-child(3)").focus({ preventScroll: true });
  }

  async function grade(g) {
    const w = queue[0];
    if (!w || busy || !revealed) return;
    busy = true;
    try {
      const after = await api("review", { word: w.id, grade: g });
      queue.shift();
      if (g === 1) queue.push(after);
      past.push({ word: w, grade: g });
      last = { word: w, again: g === 1 && after };
      if (!queue.length && waiting) {
        ({ total, words: queue } = await api("due"));
        waiting = total - queue.length;
      }
      await app.refresh();
      card(g);
      if (g >= 3) stage.append(maru("flash"));
    } catch (e) {
      toast(e.message);
      if (e.status === 404) { queue.shift(); card(); } // removed somewhere else
    }
    busy = false;
    if (stale) refresh();
  }

  async function undo() {
    if (!last || busy) return;
    busy = true;
    try {
      await api("review/undo", { word: last.word.id });
      if (last.again) queue.splice(queue.lastIndexOf(last.again), 1);
      queue.unshift(last.word);
      past.pop();
      last = null;
      await app.refresh();
      card();
    } catch (e) { toast(e.message); }
    busy = false;
    if (stale) refresh();
  }

  // Words that became due elsewhere join the end of the queue; an open card stays as it is.
  async function refresh() {
    stale = busy;
    if (busy) return;
    const due = await api("due");
    if (busy) { stale = true; return; }
    const idle = !queue.length, have = new Set(queue.map(w => w.id));
    queue.push(...due.words.filter(w => !have.has(w.id)));
    waiting = Math.max(0, due.total - queue.length);
    if (idle) return card();
    today();
    const left = queue.length + waiting;
    stage.querySelector("progress").max = past.length + left;
    stage.querySelector(".review-top span").textContent = t("{n} left", { n: number(left) });
  }

  card();
  return {
    refresh,
    keys(e) {
      if (e.repeat) return;
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z") { e.preventDefault(); return undo(); }
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.key.toLowerCase() === "u") return undo();
      const onControl = e.target.closest("button, a, input, select, textarea");
      if (!revealed && (e.key === " " || e.key === "Enter") && !onControl) { e.preventDefault(); reveal(); }
      else if (revealed && e.key.toLowerCase() === "s" && !onControl) { pronounce(queue[0]?.kana || queue[0]?.word, stage.querySelector(".answer .speak")); }
      else if (revealed && "1234".includes(e.key)) grade(+e.key);
    },
  };
}
