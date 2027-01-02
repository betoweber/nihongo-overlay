// The page works without this file; it adds the system, the steps, the sound and the colours.
const root = document.documentElement, $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const lang = root.dataset.lang, pt = lang === "pt", dark = matchMedia("(prefers-color-scheme: dark)"), still = root.classList.contains("list");
const memory = { get: k => { try { return localStorage.getItem(k); } catch { return null; } }, set: (k, v) => { try { v ? localStorage.setItem(k, v) : localStorage.removeItem(k); } catch { /* private window */ } } };

// The browser's language, until somebody chose another one here.
$$(".tray a[lang]").forEach(a => a.addEventListener("click", () => memory.set("language", a.lang.slice(0, 2))));
if (!memory.get("language") && !pt && navigator.language.startsWith("pt") && !location.hash) location.replace("pt.html" + location.search);

// Colours.
const sky = $("[data-sky]"), name = (b, text) => { b.title = text; b.setAttribute("aria-label", text); };
function dress() {
  const look = memory.get("look") || "grape", theme = memory.get("theme") || "";
  root.dataset.look = look;
  theme ? root.dataset.theme = theme : delete root.dataset.theme;
  // Milk is always light and Plain always dark.
  const only = { milk: "light", plain: "dark" }[look], mode = only || theme || (dark.matches ? "dark" : "light");
  for (const i of $$("img[data-shot]")) i.src = `img/${i.dataset.shot}-${look}-${mode}-${lang}.webp`;
  $$(".looks button").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.is === look)));
  $$("[data-mode-is]").forEach(b => { b.disabled = !!only; b.setAttribute("aria-pressed", String(b.dataset.modeIs === (only ?? theme))); });
  sky.hidden = false;
  sky.disabled = !!only;
  sky.dataset.now = mode;
  name(sky, mode === "dark" ? pt ? "Claro" : "Light" : pt ? "Escuro" : "Dark");
}
$$(".looks button").forEach(b => b.addEventListener("click", () => { memory.set("look", b.dataset.is); dress(); }));
$$("[data-mode-is]").forEach(b => b.addEventListener("click", () => { memory.set("theme", b.dataset.modeIs); dress(); }));
sky.addEventListener("click", () => { memory.set("theme", sky.dataset.now === "dark" ? "light" : "dark"); dress(); });
dark.addEventListener("change", dress);
dress();

// Sound: each file comes the first time somebody asks for it.
const sounds = {};
let playing;
function say(button) {
  const sound = sounds[button.dataset.say] ??= new Audio(`voice/${button.dataset.say}.mp3`), again = playing === sound && !sound.paused;
  playing?.pause();
  $$(".speaks").forEach(b => b.classList.remove("speaks"));
  if (again) return;
  playing = sound;
  sound.currentTime = 0;
  button.classList.add("speaks");
  sound.onended = sound.onpause = () => button.classList.remove("speaks");
  sound.play().catch(() => button.classList.remove("speaks"));
}

// The scene: 0 the line, 1 the strip, 2 a word, 3 saving it, 4 remembering it. Scrolling and clicking lead to the same steps.
const tour = $(".tour"), pin = $(".pin"), scene = $("[data-live]"), rail = $$(".rail button"), tells = $$(".tells .tell"), tiles = $$("[data-pick]", scene);
const STEPS = 5, kept = new Set();
let at = 0, word = 0, last = null, shown = false, lent = false, flying = false, moving = 0, waiting;

// Without movement the steps stand one under another, and the one with the words is the one to use.
if (still) $$(".walk .scene")[2].replaceWith(scene);

function draw() {
  scene.dataset.step = at + 1;
  rail.forEach((b, n) => { b.classList.toggle("past", n < at); n === at ? b.setAttribute("aria-current", "step") : b.removeAttribute("aria-current"); });
  tells.forEach((t, n) => t.classList.toggle("on", n === at));
  const card = at === 2 || at === 3, pick = +tiles[word].dataset.pick, back = last ?? pick;
  tiles.forEach((t, n) => { t.setAttribute("aria-expanded", String(card && n === word)); t.classList.toggle("has", kept.has(+t.dataset.pick)); });
  $$(".card", scene).forEach(c => { c.hidden = !card || +c.dataset.card !== pick; });
  $$(".review", scene).forEach(c => { c.hidden = at !== 4 || +c.dataset.card !== back; });
  $$(".keep", scene).forEach(b => { const has = kept.has(+b.closest(".card").dataset.card); b.classList.toggle("kept", has); name(b, has ? pt ? "Salva" : "Saved" : pt ? "Salvar" : "Save"); });
  $(".book", scene).classList.toggle("full", kept.size > 0 && !flying);
}
/** Whoever only looks sees the word saved too, a moment later; going back gives it back. */
function arrive(step) {
  at = step;
  clearTimeout(waiting);
  if (at === 3 && !kept.size && !still) waiting = setTimeout(() => { if (!kept.size) { lent = true; save(+tiles[word].dataset.pick); } }, 1100);
  if (at < 3 && lent) { lent = false; save(last, false); }
  draw();
}
function fly(card) {
  const from = $(".keep", card).getBoundingClientRect(), to = $(".book", scene).getBoundingClientRect(), box = scene.getBoundingClientRect();
  if (still || !from.width || !to.width) return;
  flying = true;
  const chip = document.createElement("span"), x = from.left + from.width / 2 - box.left, y = from.top + from.height / 2 - box.top, dx = to.left + to.width / 2 - box.left - x, dy = to.top + to.height / 2 - box.top - y;
  chip.className = "chip sheet";
  chip.lang = "ja";
  chip.textContent = $(".top b", card).textContent;
  chip.style.cssText = `left:${x}px;top:${y}px`;
  scene.append(chip);
  const spot = (x, y, scale) => `translate(-50%,-50%) translate(${x}px,${y}px) scale(${scale})`;
  chip.animate([{ transform: spot(0, 0, .7), opacity: 0 }, { transform: spot(0, -26, 1), opacity: 1, offset: .22 }, { transform: spot(dx * .6, Math.min(dy, 0) - 34 + dy * .3, 1), opacity: 1, offset: .62 }, { transform: spot(dx, dy, .4), opacity: .9 }], { duration: 620, easing: "cubic-bezier(.45,0,.4,1)" }).onfinish = () => {
    chip.remove();
    flying = false;
    draw();
    $(".book", scene).animate([{ scale: 1 }, { scale: 1.22 }, { scale: 1 }], { duration: 240, easing: "ease-out" });
  };
}
function save(pick, on = true) {
  if (on === kept.has(pick)) return;
  on ? kept.add(pick) : kept.delete(pick);
  last = on ? pick : [...kept].at(-1) ?? null;
  if (on) fly($(`.card[data-card="${pick}"]`, scene));
  draw();
}
const pinned = () => !still && getComputedStyle(pin).position === "sticky";
const room = () => tour.offsetHeight - pin.offsetHeight, start = () => tour.getBoundingClientRect().top + scrollY - parseFloat(getComputedStyle(pin).top || 0);
/** To a step, by a click: the page goes where scrolling would have shown it. */
function go(step) {
  arrive(step);
  if (!pinned()) return;
  moving = Date.now() + 1200;
  scrollTo({ top: start() + room() * (step + .45) / STEPS, behavior: "smooth" });
}
function follow() {
  if (Date.now() < moving || !pinned()) return;
  const part = Math.min(Math.max((scrollY - start()) / room(), 0), .9999) * STEPS, step = Math.floor(part);
  if (step !== at) arrive(step);
}
addEventListener("scroll", follow, { passive: true });
addEventListener("resize", follow);
addEventListener("scrollend", () => { moving = 0; });
for (const own of ["wheel", "touchstart"]) addEventListener(own, () => { moving = 0; }, { passive: true });
new IntersectionObserver(([e]) => { shown = e.isIntersecting; }, { threshold: .5 }).observe(scene);

addEventListener("keydown", e => {
  if (e.key !== "F8" || !e.shiftKey || !shown) return;
  e.preventDefault();
  go(at ? 0 : 1);
});
document.addEventListener("click", e => {
  const b = e.target.closest("button");
  if (!b) return;
  if (b.dataset.go) {
    go(+b.dataset.go);
    // Reading the line again brings a new strip, as in the app.
    if ("again" in b.dataset) { const strip = $(".strip", scene); strip.classList.remove("told"); $(".turn", strip).setAttribute("aria-pressed", "false"); if (!still) strip.animate([{ opacity: 0, translate: "0 14px" }, {}], { duration: 320, easing: "ease-out" }); }
  }
  else if (b.dataset.say) say(b);
  else if (b.dataset.pick) {
    const n = tiles.indexOf(b), same = n === word && (at === 2 || at === 3);
    word = n;
    if (same) go(1); else if (at === 2 || at === 3) draw(); else go(2);
  } else if ("keep" in b.dataset) {
    const pick = +b.closest(".card").dataset.card;
    lent = false;
    save(pick, !kept.has(pick));
    if (kept.has(pick) && at === 2) go(3);
  } else if ("translate" in b.dataset) b.setAttribute("aria-pressed", String($(".strip", scene).classList.toggle("told")));
  else if ("copy" in b.dataset) { navigator.clipboard?.writeText($(".say span", scene).textContent); b.classList.add("done"); setTimeout(() => b.classList.remove("done"), 1200); }
});
$$("details", scene).forEach(d => d.addEventListener("toggle", () => { const card = d.closest(".card"); if (d.open) card.scrollTop = card.scrollHeight; }));
if (still) at = 2;
draw();
follow();

// The download for this system; a phone gets the address to send.
const agent = navigator.userAgent, phone = /Android|iPhone|iPad/.test(agent) || /Mac/.test(agent) && navigator.maxTouchPoints > 1;
const system = new URLSearchParams(location.search).get("s") || (/Windows/.test(agent) ? "windows" : /Mac/.test(agent) ? "mac" : "linux");
function show(s) {
  $$(".sys").forEach(x => x.classList.toggle("on", x.id === s));
  $$("[data-s]").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.s === s)));
}
$$("[data-s]").forEach(b => b.addEventListener("click", () => show(b.dataset.s)));
show(system);
const main = $("[data-get]"), called = { windows: "Windows", linux: "Linux", mac: "Mac" }[system];
const share = () => { const url = location.href.split("#")[0]; navigator.share ? navigator.share({ title: "Ukiwa", url }).catch(() => {}) : navigator.clipboard?.writeText(url); };
if (phone) {
  $(".phone-get").hidden = false;
  $(".tabs").hidden = true;
  $$(".sys").forEach(x => x.classList.remove("on"));
  for (const b of [main, $(".get-it")]) {
    b.innerHTML = $("[data-share]").innerHTML;
    name(b, $(".caption").textContent);
    b.addEventListener("click", e => { e.preventDefault(); share(); });
  }
  main.after($(".caption").cloneNode(true));
  $("[data-share]").addEventListener("click", share);
} else {
  $("b", main).insertAdjacentHTML("beforebegin", `<svg class="logo ${system}" viewBox="0 0 24 24" aria-hidden="true"><use href="#logo-${system}"/></svg>`);
  name(main, pt ? `Baixar para ${called}` : `Download for ${called}`);
}
// On a Mac the keys of the top row do other things without Fn.
if (!phone && system === "mac") $$(".keys").forEach(k => k.insertAdjacentHTML("afterbegin", "<kbd>Fn</kbd>"));
$$(".code button").forEach(b => b.addEventListener("click", async () => {
  await navigator.clipboard.writeText(b.previousElementSibling.innerText);
  b.innerHTML = '<svg class="i" viewBox="0 0 24 24"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>';
}));
