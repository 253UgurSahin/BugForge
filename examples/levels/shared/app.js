/* Tidewatch: what the page does, at every level. No motion here: the levels add that on top.
   - the theme switch (remembered; no choice yet: the system's theme)
   - the planner dialog, opened by every [data-open-plan], with the harbour of [data-to] chosen
   - "Show as table" for the tide chart
   - a short note after planning, read out by screen readers */

const root = document.documentElement;
const KEY = "tidewatch-theme";

/* ---- theme ----------------------------------------------------------------------------------------- */
const themeButton = document.getElementById("theme");
function currentTheme() {
  return root.dataset.theme || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
}
function showTheme() {
  if (!themeButton) return;
  const dark = currentTheme() === "dark";
  themeButton.setAttribute("aria-pressed", String(dark));
  themeButton.querySelector(".label").textContent = dark ? "Light" : "Dark";
  themeButton.setAttribute("aria-label", dark ? "Switch to the light theme" : "Switch to the dark theme");
}
if (themeButton) {
  themeButton.addEventListener("click", () => {
    root.dataset.theme = currentTheme() === "dark" ? "light" : "dark";
    try { localStorage.setItem(KEY, root.dataset.theme); } catch (e) { /* private mode: not remembered */ }
    showTheme();
    document.dispatchEvent(new CustomEvent("themechange"));
  });
  showTheme();
}

/* ---- the planner ------------------------------------------------------------------------------------ */
const dialog = document.getElementById("plan");
const form = dialog && dialog.querySelector("form");
const toast = document.getElementById("toast");
let toastTimer = 0;

document.addEventListener("click", (event) => {
  const opener = event.target.closest("[data-open-plan]");
  if (!opener || !dialog) return;
  const to = opener.getAttribute("data-to");
  if (to) form.elements.to.value = to;
  dialog.showModal();
  form.elements[to ? "date" : "to"].focus();
});

if (dialog) {
  dialog.querySelectorAll("[data-close]").forEach((button) => button.addEventListener("click", () => dialog.close()));
  dialog.addEventListener("click", (event) => { if (event.target === dialog) dialog.close(); });
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    if (!form.reportValidity()) return;
    const to = form.elements.to.value;
    dialog.close();
    say(`Passage to ${to} planned. Best window: today 10:58 to 17:01.`);
  });
}

function say(text) {
  if (!toast) return;
  toast.querySelector("[data-text]").textContent = text;
  toast.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { toast.hidden = true; }, 5000);
}

/* ---- the chart as a table --------------------------------------------------------------------------- */
const tableButton = document.getElementById("table-toggle");
const tableBox = document.getElementById("tide-table");
if (tableButton && tableBox) {
  tableButton.addEventListener("click", () => {
    const open = tableBox.hidden;
    tableBox.hidden = !open;
    tableButton.setAttribute("aria-expanded", String(open));
    tableButton.textContent = open ? "Hide table" : "Show as table";
  });
}
