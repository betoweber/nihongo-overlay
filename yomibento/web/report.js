// Telling a problem with a text. Nothing leaves this computer before the button is pressed, and then only what the page shows.
import { api, art, captioned, drawnButton, el, heading, ja, msg, pair, t, toast } from "./common.js";

const KINDS = [["翻訳", msg("Wrong translation"), msg("The translation says something else.")],
  ["言葉", msg("Wrong word"), msg("Words joined or cut, or another reading or meaning.")],
  ["音声", msg("Wrong sound"), msg("What you hear is not what is written.")],
  ["文字", msg("Text not read"), msg("Letters missing or mistaken, or no text found.")],
  ["その他", msg("Something else"), msg("Say what happened below.")]];
const WIDEST = 1920, HEAVIEST = 1_900_000; // of the picture as it is sent: pixels, letters of base64

let line = null;
/** Opens the page for a line that Study has. */
export function reportLine(s) {
  line = s;
  location.hash = "report";
}

export default async function report(box, app) {
  const fromLine = !!line;
  const told = line || (app.state.hosted ? {} : await api("report"));
  const own = !fromLine && told.picture;
  line = null;
  let kind = "", drawn = false, changed = false, turn = 0, shown = false, sending = false;

  const field = (japanese, name, value, rows) => {
    const area = el("textarea", { rows, maxlength: 4000 });
    area.value = value || "";
    return [el("label", { class: "stacked" }, el("span", {}, pair(japanese, name)), area), area];
  };
  const [textRow, text] = field("本文", t("Japanese text"), told.text, 2);
  const [translationRow, translation] = field("翻訳", t("Translation"), told.translation, 2);
  const [moreRow, more] = field("説明", t("What happened, and where (optional)"), "", 3);
  text.lang = "ja";

  const kinds = el("div", { class: "levels kinds", role: "group", "aria-label": t("What is wrong?") }, KINDS.map(([japanese, name, about]) =>
    el("button", { type: "button", "aria-pressed": "false", onclick: e => {
      kind = name; // in English when sent, whatever the language here
      for (const b of kinds.children) b.setAttribute("aria-pressed", String(b === e.currentTarget));
    } }, ja(japanese, "level-jp"), el("span", { class: "level-name" }, t(name)), el("span", { class: "soft" }, t(about)))));

  // The picture. Dragging over it covers a part, in the picture itself.
  const canvas = el("canvas", { "aria-label": t("The picture") });
  const pen = canvas.getContext("2d");
  let from = null;
  const at = e => { const r = canvas.getBoundingClientRect(); return [(e.clientX - r.left) * canvas.width / r.width, (e.clientY - r.top) * canvas.height / r.height]; };
  const cover = e => {
    const [x, y] = at(e);
    pen.putImageData(from.before, 0, 0);
    pen.fillStyle = "#000";
    pen.fillRect(Math.min(x, from.x), Math.min(y, from.y), Math.abs(x - from.x), Math.abs(y - from.y));
  };
  canvas.addEventListener("pointerdown", e => {
    if (from || e.button) return;
    const [x, y] = at(e);
    from = { id: e.pointerId, x, y, before: pen.getImageData(0, 0, canvas.width, canvas.height) };
    canvas.setPointerCapture(e.pointerId);
  });
  canvas.addEventListener("pointermove", e => from?.id === e.pointerId && cover(e));
  canvas.addEventListener("pointerup", e => { if (from?.id !== e.pointerId) return; cover(e); from = null; changed = true; ready(); });
  canvas.addEventListener("pointercancel", e => { if (from?.id !== e.pointerId) return; pen.putImageData(from.before, 0, 0); from = null; });
  async function draw(blob, own) {
    const mine = ++turn;
    try {
      const picture = await createImageBitmap(await blob);
      if (mine !== turn) return; // another was chosen meanwhile
      from = null;
      changed = !own;
      canvas.width = picture.width;
      canvas.height = picture.height;
      pen.drawImage(picture, 0, 0);
      drawn = true;
      ready();
    } catch { toast(t("The picture could not be opened.")); }
  }
  const original = () => draw(fetch("/api/report/picture").then(r => r.blob()), true);
  const pick = el("input", { type: "file", accept: "image/*", hidden: true, onchange: () => {
    if (pick.files[0]) draw(pick.files[0]);
    pick.value = "";
  } });
  // As a JPEG that is small enough, in base64.
  function packed() {
    const small = document.createElement("canvas"), scale = Math.min(1, WIDEST / canvas.width, WIDEST / canvas.height);
    small.width = Math.max(1, Math.round(canvas.width * scale));
    small.height = Math.max(1, Math.round(canvas.height * scale));
    small.getContext("2d").drawImage(canvas, 0, 0, small.width, small.height);
    for (const quality of [0.9, 0.75, 0.5, 0.25]) {
      const out = small.toDataURL("image/jpeg", quality).split(",")[1];
      if (out.length <= HEAVIEST) return out;
    }
    throw new Error(t("The picture is too large."));
  }
  const startOver = own ? captioned(drawnButton("undo", "元に戻す", t("Start over"), { onclick: original })) : null;
  const tools = el("div", { class: "actions told" },
    captioned(drawnButton("picture", "選ぶ", own ? t("Choose another") : t("Choose a picture"), { onclick: () => pick.click() })),
    startOver);
  const frame = el("div", { class: "report-picture" },
    el("p", { class: "report-drawn" }, t("Drag over the picture to cover a part of it.")), canvas, tools, pick);
  const include = el("label", { class: "check" }, el("input", { type: "checkbox", onchange: e => {
    shown = e.target.checked;
    if (shown && own && !drawn) original();
    ready();
  } }), el("span", {}, pair("画像", t("Include a picture"))));
  const about = el("p", { class: "soft" }, own ? told.whole ? t("It shows the screen, taken when you clicked in the overlay. It is only on this computer until you send it.")
    : t("It shows the window you were reading, taken when you clicked in the overlay. It is only on this computer until you send it.")
    : t("Choose one from this computer. It stays here until you send it."));

  const go = drawnButton("send", "送る", t("Send"), { class: "primary", onclick: send });
  const said = captioned(go);
  const busy = on => {
    sending = go.disabled = on;
    go.lastChild.textContent = on ? "送信中" : "送る";
    go.title = on ? t("Sending…") : t("Send");
    go.setAttribute("aria-label", go.title);
    said.lastChild.textContent = go.title;
  };
  busy(false);
  const forget = () => { if (!fromLine && told.id) api("report/" + told.id, null, "DELETE").catch(() => {}); app.state.report = false; };
  async function send() {
    if (sending) return;
    if (!kind) { kinds.scrollIntoView({ block: "center" }); return toast(t("Choose what is wrong first.")); }
    const picture = shown && drawn;
    if (!text.value.trim() && !more.value.trim() && !picture) { more.focus(); return toast(t("Say what happened, or include a picture.")); }
    busy(true);
    try {
      await api("report", { kind, japanese: text.value, translation: translation.value, more: more.value, picture: picture ? packed() : "" });
      forget();
      box.replaceChildren(heading("報告", t("Report a problem")), el("div", { class: "finish", role: "status" }, el("div", { class: "cheer" }, art("nothing-due")),
        el("h2", { lang: "ja" }, "ありがとう！"), el("p", { class: "lead" }, t("Your report was sent. Thank you!")),
        el("div", { class: "actions" }, captioned(drawnButton("lines", "台詞", t("Lines"), { tag: "a", class: "button primary", href: "#lines" })))));
    } catch (e) { toast(e.message); } finally { busy(false); }
  }
  function ready() {
    frame.hidden = !shown;
    for (const part of [...frame.querySelectorAll(".report-drawn"), canvas]) part.hidden = !drawn;
    if (startOver) startOver.hidden = !changed;
  }
  ready();

  box.replaceChildren(heading("報告", t("Report a problem")),
    el("section", { class: "report" }, el("h2", {}, ja("何が違いますか"), " ", el("span", { class: "tr" }, t("What is wrong?"))), kinds,
      textRow, translationRow, moreRow, el("div", {}, include, about, frame), el("div", { class: "actions told" }, said),
      el("p", { class: "soft" }, t("Only what is on this page is sent, with the version of Ukiwa and your system. Only the makers of Ukiwa see it."))));
  // Shown again, in another language or for another report, it is still this page.
  return { leave: () => { if (location.hash !== "#report") forget(); } };
}
