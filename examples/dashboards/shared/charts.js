/* Small flat charts for the example dashboards: bars, lines, sparklines and a value matrix, drawn as
   inline SVG at the width of their box and redrawn when it changes. Labels sit in clear space, in the
   page's own type. No library. Every chart has a text alternative in the page (a table or a summary). */

const NS = "http://www.w3.org/2000/svg";
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const nice = (max) => {                                  // the next round number: 120 for 102, 40 for 38
  const p = 10 ** Math.floor(Math.log10(max || 1));
  return [1, 1.2, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10].find((m) => m * p >= max) * p;
};

function frame(box, height, draw) {
  const svg = document.createElementNS(NS, "svg");
  svg.setAttribute("aria-hidden", "true");
  box.replaceChildren(svg);
  const paint = () => {
    const w = box.clientWidth;
    if (!w) return;
    svg.setAttribute("viewBox", `0 0 ${w} ${height}`);
    svg.setAttribute("height", height);
    svg.innerHTML = draw(w, height);
    box.dispatchEvent(new CustomEvent("drawn"));
  };
  const resize = new ResizeObserver(paint);
  resize.observe(box);
  paint();
  return paint;
}

/* bars sorted by the caller; horizontal, label left, value right; each bar may link somewhere */
export function bars(box, rows, { href, format = String, highlight } = {}) {
  const row = 34;
  return frame(box, rows.length * row, (w) => {
    const labelW = Math.min(170, w * 0.42), valueW = 64, plot = Math.max(40, w - labelW - valueW - 16);
    const max = Math.max(...rows.map((r) => r.value));
    return rows.map((r, i) => {
      const y = i * row, bw = Math.max(2, (r.value / max) * plot);
      const muted = highlight && highlight !== r.key ? " bar--muted" : "";
      const bar = `<text x="0" y="${y + 21}">${esc(r.label)}</text>
        <rect class="bar${muted}" x="${labelW}" y="${y + 8}" width="${bw}" height="18" rx="3" style="--i:${i}"/>
        <text class="lbl" x="${labelW + bw + 8}" y="${y + 21}">${esc(format(r.value))}</text>`;
      return href ? `<a href="${esc(href(r))}" aria-label="${esc(r.label)}: ${esc(format(r.value))}">${bar}</a>` : bar;
    }).join("");
  });
}

/* vertical bars over time (hours, days): a few axis labels, values on the tallest */
export function columns(box, rows, { height = 200, format = String, every = 1 } = {}) {
  return frame(box, height, (w) => {
    const top = 22, bottom = 24, plotH = height - top - bottom;
    const max = nice(Math.max(...rows.map((r) => r.value)));
    const step = w / rows.length, bw = Math.max(4, step * 0.62);
    const peak = rows.reduce((a, r) => (r.value > a.value ? r : a), rows[0]);
    return `<line class="grid" x1="0" x2="${w}" y1="${top + plotH}" y2="${top + plotH}"/>` + rows.map((r, i) => {
      const h = (r.value / max) * plotH, x = i * step + (step - bw) / 2, y = top + plotH - h;
      const label = i % every === 0 ? `<text x="${x + bw / 2}" y="${height - 4}" text-anchor="middle">${esc(r.label)}</text>` : "";
      const value = r === peak ? `<text class="lbl" x="${x + bw / 2}" y="${y - 6}" text-anchor="middle">${esc(format(r.value))}</text>` : "";
      return `<rect class="bar" x="${x}" y="${y}" width="${bw}" height="${h}" rx="3" style="--i:${i}"/>${label}${value}`;
    }).join("");
  });
}

/* lines over time: series [{ name, values, faint }], labels at the end of each line */
export function lines(box, labels, series, { height = 240, format = String, every = 1 } = {}) {
  return frame(box, height, (w) => {
    const left = 44, right = 96, top = 12, bottom = 26, plotW = w - left - right, plotH = height - top - bottom;
    const max = nice(Math.max(...series.flatMap((s) => s.values)));
    const x = (i) => left + (i / (labels.length - 1)) * plotW, y = (v) => top + plotH - (v / max) * plotH;
    const grid = [0, 0.5, 1].map((f) => `<line class="grid" x1="${left}" x2="${left + plotW}" y1="${y(max * f)}" y2="${y(max * f)}"/>
      <text x="${left - 8}" y="${y(max * f) + 5}" text-anchor="end">${esc(format(max * f))}</text>`).join("");
    const lastN = labels.length - 1;                         // the last label, unless it would touch the one before
    const axis = labels.map((l, i) => i === lastN || (i % every === 0 && lastN - i > every / 2)
      ? `<text x="${x(i)}" y="${height - 4}" text-anchor="${i === 0 ? "start" : i === labels.length - 1 ? "end" : "middle"}">${esc(l)}</text>` : "").join("");
    // end labels in clear space: two that would touch are pushed apart
    const ends = series.map((s) => { const last = s.values.length - 1; return { x: x(last) + 8, y: y(s.values[last]) + 5 }; });
    const order = ends.map((e, i) => i).sort((a, b) => ends[a].y - ends[b].y);
    for (let k = 1; k < order.length; k++) {
      const a = ends[order[k - 1]], b = ends[order[k]];
      if (Math.abs(a.x - b.x) < 60 && b.y - a.y < 16) { const mid = (a.y + b.y) / 2; a.y = mid - 8; b.y = mid + 8; }
    }
    const paths = series.map((s, n) => {
      const d = s.values.map((v, i) => `${i ? "L" : "M"}${x(i).toFixed(1)} ${y(v).toFixed(1)}`).join(" ");
      return `<path class="line${s.faint ? " line--2" : ""}" d="${d}" pathLength="1" data-series="${n}"/>
        <text class="${s.faint ? "" : "lbl"}" x="${ends[n].x}" y="${ends[n].y}">${esc(s.name)}</text>`;
    }).join("");
    return grid + axis + paths;
  });
}

/* a sparkline: the shape only, no axis */
export function spark(box, values) {
  return frame(box, 32, (w) => {
    const max = Math.max(...values), min = Math.min(...values), span = max - min || 1;
    const d = values.map((v, i) => `${i ? "L" : "M"}${((i / (values.length - 1)) * w).toFixed(1)} ${(28 - ((v - min) / span) * 24).toFixed(1)}`).join(" ");
    return `<path d="${d}"/>`;
  });
}

/* a value matrix: rows x columns, each cell shaded from the accent, its value printed when it fits */
export function matrix(box, rowLabels, colLabels, cells, { format = String } = {}) {
  const cell = 34;
  return frame(box, rowLabels.length * cell + 22, (w) => {
    const left = 44, cw = (w - left) / colLabels.length, max = Math.max(...cells.flat());
    const head = colLabels.map((c, j) => (j % 2 === 0 ? `<text x="${left + j * cw + cw / 2}" y="14" text-anchor="middle">${esc(c)}</text>` : "")).join("");
    const body = rowLabels.map((r, i) => `<text x="0" y="${22 + i * cell + 22}">${esc(r)}</text>` + cells[i].map((v, j) => {
      const t = v / max, dark = t > 0.55;
      return `<rect x="${left + j * cw + 1}" y="${22 + i * cell + 1}" width="${cw - 2}" height="${cell - 2}" rx="3"
        style="fill: color-mix(in srgb, var(--accent) ${Math.round(8 + t * 82)}%, var(--surface))"><title>${esc(r)} ${esc(colLabels[j])}: ${esc(format(v))}</title></rect>
        ${cw > 34 ? `<text x="${left + j * cw + cw / 2}" y="${22 + i * cell + 23}" text-anchor="middle" class="v" style="fill:${dark ? "var(--on-accent)" : "var(--text)"}">${esc(format(v))}</text>` : ""}`;
    }).join("")).join("");
    return head + body;
  });
}

/* a number counts up once to the value already in the markup (reduced motion: it stays as it is) */
export function countUp(el, { duration = 600, decimals = 0, format } = {}) {
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const target = Number(el.dataset.value), start = performance.now();
  const show = format || ((v) => v.toLocaleString(document.documentElement.lang, { minimumFractionDigits: decimals, maximumFractionDigits: decimals }));
  const step = (now) => {
    const t = Math.min(1, (now - start) / duration);
    el.textContent = show(target * (1 - (1 - t) ** 3));
    if (t < 1) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}

/* theme: remembered with the rest of the gallery; no choice yet: the system's */
export function themeButton(button) {
  const root = document.documentElement;
  const current = () => root.dataset.theme || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
  const show = () => { button.setAttribute("aria-pressed", String(current() === "dark")); };
  button.addEventListener("click", () => {
    root.dataset.theme = current() === "dark" ? "light" : "dark";
    try { localStorage.setItem("tidewatch-theme", root.dataset.theme); } catch (e) { /* not remembered */ }
    show();
  });
  show();
}
