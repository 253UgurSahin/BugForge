/* Tidewatch, level 2: Lively. The motion that needs a script, on top of level.css:
   - sections and cards below the first screen rise in once as they reach the view (IntersectionObserver)
   - the figures of "Today" count up from zero the first time they are seen
   Reduced motion: nothing is hidden and every figure shows its value at once. Nothing loops. */

const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
const root = document.documentElement;

if (!reduce && "IntersectionObserver" in window) {
  root.classList.add("js-reveal");

  const targets = [...document.querySelectorAll(".section__head, .tiles > *, .chart, .passages > li")];
  targets.forEach((el) => {
    if (!el.classList.contains("chart")) el.setAttribute("data-reveal", "");
    const list = el.parentElement;
    if (list.matches(".tiles, .passages")) el.style.setProperty("--i", [...list.children].indexOf(el));
  });

  const seen = new IntersectionObserver((entries) => {
    for (const entry of entries) {
      if (!entry.isIntersecting) continue;
      entry.target.classList.add("is-in");
      seen.unobserve(entry.target);
      entry.target.querySelectorAll("[data-count]").forEach(countUp);
    }
  }, { rootMargin: "0px 0px -10% 0px", threshold: 0.15 });
  targets.forEach((el) => seen.observe(el));
}

/* a figure counts up to its value over 0.9 s, easing out, with as many decimals as the value has */
function countUp(el) {
  const target = Number(el.dataset.count);
  const decimals = (el.dataset.count.split(".")[1] || "").length;
  const start = performance.now();
  const duration = 900;
  const step = (now) => {
    const t = Math.min(1, (now - start) / duration);
    const eased = 1 - Math.pow(1 - t, 3);
    el.textContent = (target * eased).toFixed(decimals);
    if (t < 1) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}
