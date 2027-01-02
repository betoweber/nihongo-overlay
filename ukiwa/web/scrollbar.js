// The page's scrollbar, over the page: it takes no room, so nothing moves aside when it comes and there is
// no empty strip when it is gone. Phones and most Macs have one like that of their own.
import { el } from "./common.js";

export function scrollbar(main) {
  const probe = el("div", { class: "scroll-probe" });
  document.body.append(probe);
  const takes = probe.offsetWidth - probe.clientWidth;
  probe.remove();
  if (!takes) return;
  const page = document.documentElement, thumb = el("div"), track = el("div", { id: "scrollbar", "aria-hidden": "true" }, thumb);
  document.body.append(track);
  page.classList.add("own-scrollbar");
  let held = null, asked = 0;
  const far = () => page.scrollHeight - innerHeight;
  const free = () => track.clientHeight - thumb.offsetHeight;
  function draw() {
    asked = 0;
    track.hidden = far() < 1;
    if (track.hidden) return;
    thumb.style.height = Math.max(40, track.clientHeight * innerHeight / page.scrollHeight) + "px";
    thumb.style.transform = `translateY(${free() * Math.min(1, Math.max(0, scrollY / far()))}px)`;
  }
  const soon = () => { asked ||= requestAnimationFrame(draw); };
  addEventListener("scroll", soon, { passive: true });
  addEventListener("resize", soon);
  new ResizeObserver(soon).observe(main);
  // A hint hangs below the page without making it larger.
  new MutationObserver(soon).observe(main, { childList: true, subtree: true });
  thumb.addEventListener("pointerdown", e => {
    if (e.button) return;
    e.preventDefault();
    held = { from: e.clientY, at: scrollY };
    thumb.setPointerCapture(e.pointerId);
  });
  thumb.addEventListener("pointermove", e => {
    if (held) scrollTo({ top: held.at + (e.clientY - held.from) * far() / Math.max(1, free()), behavior: "instant" });
  });
  for (const end of ["pointerup", "pointercancel"]) thumb.addEventListener(end, () => { held = null; });
  soon();
}
