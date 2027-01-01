// The page works without this file; it adds the system, the steps, the colours and the strip to try.
const root = document.documentElement, $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const lang = root.dataset.lang, pt = lang === "pt", dark = matchMedia("(prefers-color-scheme: dark)");
const memory = { get: k => { try { return localStorage.getItem(k); } catch { return null; } }, set: (k, v) => { try { v ? localStorage.setItem(k, v) : localStorage.removeItem(k); } catch { /* private window */ } } };
root.classList.add("js");

// The browser's language, until somebody chose another one here.
$$(".bar .pick a").forEach(a => a.addEventListener("click", () => memory.set("language", a.lang.slice(0, 2))));
if (!memory.get("language") && !pt && navigator.language.startsWith("pt") && !location.hash) location.replace("pt.html" + location.search);

// Colours: every picture of the app exists in all of them.
const sky = $("[data-sky]");
function dress() {
  const look = memory.get("look") || "grape", theme = memory.get("theme") || "";
  root.dataset.look = look;
  theme ? root.dataset.theme = theme : delete root.dataset.theme;
  const mode = look === "milk" ? "light" : look === "plain" ? "dark" : theme || (dark.matches ? "dark" : "light");
  for (const i of $$("img[data-shot]")) i.src = `img/${i.dataset.shot}-${look}-${"mode" in i.dataset ? mode + "-" : ""}${lang}.webp`;
  $$(".looks button").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.is === look)));
  $$("[data-mode-is]").forEach(b => {
    // Milk is always light and Plain always dark.
    const only = { milk: "light", plain: "dark" }[look];
    b.disabled = !!only;
    b.setAttribute("aria-pressed", String(b.dataset.modeIs === (only ?? theme)));
  });
  // At the top: one press for the other one.
  sky.hidden = false;
  sky.disabled = look === "milk" || look === "plain";
  sky.dataset.now = mode;
  sky.title = mode === "dark" ? pt ? "Claro" : "Light" : pt ? "Escuro" : "Dark";
  sky.setAttribute("aria-label", sky.title);
}
$$(".looks button").forEach(b => b.addEventListener("click", () => { memory.set("look", b.dataset.is); dress(); }));
$$("[data-mode-is]").forEach(b => b.addEventListener("click", () => { memory.set("theme", b.dataset.modeIs); dress(); }));
sky.addEventListener("click", () => { memory.set("theme", sky.dataset.now === "dark" ? "light" : "dark"); dress(); });
dark.addEventListener("change", dress);
dress();

// The step in the middle of the window is the one the picture shows.
const steps = $$(".steps li"), stage = $(".stage");
const middle = () => innerWidth > 900 ? innerHeight / 2 : Math.min(innerHeight * .58, 440) + innerHeight * .2;
function follow() {
  const at = steps.findLastIndex(s => s.getBoundingClientRect().top < middle());
  const n = Math.max(at, 0);
  if (stage.dataset.step === String(n + 1)) return;
  stage.dataset.step = n + 1;
  steps.forEach((s, i) => s.classList.toggle("on", i === n));
}
addEventListener("scroll", follow, { passive: true });
addEventListener("resize", follow);
follow();

// Two verbs to take apart.
$$("[data-verbs] button").forEach((b, n, all) => b.addEventListener("click", () => {
  all.forEach(x => x.setAttribute("aria-pressed", String(x === b)));
  $$(".stairs").forEach((s, i) => s.classList.toggle("on", i === n));
}));

// The strip to try: what the app says about each word.
const KEEP = [["M5 4h11l4 4v11a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1zM8.5 4v4.5h6V4M8 20v-6h8v6", "保存"], ["M5 12.5l4.5 4.5L19 7.5", "保存済み"]]
  .map(([d, text]) => `<span aria-hidden="true"><svg class="i" viewBox="0 0 24 24"><path d="${d}"/></svg><b lang="ja">${text}</b></span>`).join("");
const WORDS = [{"w": "勇者", "r": "ゆうしゃ", "k": "n", "jp": "名詞", "kind": ["noun", "substantivo"], "say": [["hero; the brave; man of valour (valor)"]]}, {"w": "よ", "r": "", "k": "pa", "jp": "助詞", "kind": ["particle", "partícula"], "say": [["tells the listener something new, with emphasis.", "avisa o ouvinte de algo novo, com ênfase."]]}, {"w": "この", "r": "", "k": "o", "jp": "連体詞", "kind": ["pre-noun word", "pré-nominal"], "say": [["this"], ["last (couple of years, etc.); these; past; this"]]}, {"w": "村", "r": "むら", "k": "n", "jp": "名詞", "kind": ["noun", "substantivo"], "say": [["village"]]}, {"w": "を", "r": "", "k": "pa", "jp": "助詞", "kind": ["particle", "partícula"], "say": [["marks the object of the action. Read o.", "marca o objeto da ação. Lê-se o."]]}, {"w": "救ってくれない", "r": "すくってくれない", "k": "v", "jp": "動詞", "kind": ["verb", "verbo"], "say": [["救ってくれ<b>ない</b> → 救<b>ってくれる</b> → 救う"], ["to rescue (someone); to save; to help (out of a difficulty); to relieve (from)"]]}, {"w": "か", "r": "", "k": "pa", "jp": "助詞", "kind": ["particle", "partícula"], "say": [["makes a question. Between options: “or”.", "forma uma pergunta. Entre opções: “ou”."]]}], sheet = $(".word-sheet"), kept = new Set();
$$(".tiles button").forEach((b, n, all) => b.addEventListener("click", () => {
  const w = WORDS[n], open = b.getAttribute("aria-expanded") === "true";
  all.forEach(x => x.setAttribute("aria-expanded", "false"));
  sheet.hidden = open;
  if (open) return;
  b.setAttribute("aria-expanded", "true");
  sheet.style.setProperty("--k", `var(--${w.k})`);
  sheet.innerHTML = `<div class="w-top"><b lang="ja">${w.w}</b><small lang="ja">${w.r}</small></div><div class="w-row"><span class="kind"><span lang="ja">${w.jp}</span> ${w.kind[+pt]}</span><button type="button" class="keep">${KEEP}</button></div>` + w.say.map(s => `<p class="w-say">${s[+pt] ?? s[0]}</p>`).join("");
  const keep = $(".keep", sheet), draw = () => { keep.className = "keep" + (kept.has(n) ? " kept" : ""); keep.title = kept.has(n) ? pt ? "Salva" : "Saved" : pt ? "Salvar" : "Save"; keep.setAttribute("aria-label", keep.title); };
  keep.addEventListener("click", () => { kept.has(n) ? kept.delete(n) : kept.add(n); draw(); });
  draw();
  sheet.style.animation = "none"; sheet.offsetWidth; sheet.style.animation = "";
}));
$$(".tiles button")[0].click();

// The download for this system; a phone gets the address to send.
const agent = navigator.userAgent, phone = /Android|iPhone|iPad/.test(agent) || /Mac/.test(agent) && navigator.maxTouchPoints > 1;
const system = new URLSearchParams(location.search).get("s") || (/Windows/.test(agent) ? "windows" : /Mac/.test(agent) ? "mac" : "linux");
function show(s) {
  $$(".sys").forEach(x => x.classList.toggle("on", x.id === s));
  $$("[data-s]").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.s === s)));
}
$$("[data-s]").forEach(b => b.addEventListener("click", () => show(b.dataset.s)));
show(system);
const name = { windows: "Windows", linux: "Linux", mac: "Mac" }[system], share = () => navigator.share ? navigator.share({ title: "Ukiwa", url: location.href.split("#")[0] }).catch(() => {}) : navigator.clipboard?.writeText(location.href.split("#")[0]);
if (phone) {
  $(".phone-get").hidden = false;
  $(".tabs").hidden = true;
  $$(".sys").forEach(x => x.classList.remove("on"));
  const top = $("[data-get]");
  top.innerHTML = $("[data-share]").innerHTML;
  top.title = $(".caption").textContent;
  top.setAttribute("aria-label", top.title);
  top.after($(".caption").cloneNode(true));
  top.addEventListener("click", e => { e.preventDefault(); share(); });
  $("[data-share]").addEventListener("click", share);
} else {
  const top = $("[data-get]");
  $("b", top).insertAdjacentHTML("beforebegin", `<svg class="logo ${system}" viewBox="0 0 24 24" aria-hidden="true"><use href="#logo-${system}"/></svg>`);
  top.title = pt ? `Baixar para ${name}` : `Download for ${name}`;
  top.setAttribute("aria-label", top.title);
}
// On a Mac the keys of the top row do other things without Fn.
if (!phone && system === "mac") $$(".keys").forEach(k => k.insertAdjacentHTML("afterbegin", "<kbd>Fn</kbd>"));
$$(".code button").forEach(b => b.addEventListener("click", async () => {
  await navigator.clipboard.writeText(b.previousElementSibling.innerText);
  b.innerHTML = '<svg class="i" viewBox="0 0 24 24"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>';
}));
