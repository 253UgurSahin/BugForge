// Measures how busy a screen is, in the browser, for ../forge-ux/uxcheck.py to judge.
// Copy this file to forge-work/ux/uxmeasure.mjs and run it from the project folder (or from e2e/ when
// Playwright is installed there). It reads pages; it changes nothing.
//
//   node forge-work/ux/uxmeasure.mjs http://localhost:8080 forge-work/ux/measure.json / /dashboard
//   node forge-work/ux/uxmeasure.mjs BASE OUT.json /app --state e2e/.auth/alice.json
//   node forge-work/ux/uxmeasure.mjs BASE OUT.json --width 1440 /           (one width only)
//
// Every PATH is opened at 1440 and at 390 wide (light theme, reduced motion off), and what a person
// sees in the FIRST SCREEN (the window, no scroll) is counted, plus a few things of the whole page:
//   primary       filled buttons in a strong colour in the first screen (one main action per screen)
//   nav           links in the main menu (the first visible <nav>, or the header's links)
//   clickable     buttons, links and fields in the first screen
//   families      font families of visible text          sizes   font sizes of visible text (px)
//   weights       font weights of visible text           body    the font size of most visible text
//   accents       strong colour families (hues) on text, backgrounds and borders
//   radii         corner radii of boxes and buttons       shadows  box shadows
//   looping       elements that keep animating forever    fields   form fields on the page
//   longest       the longest line of body text, in characters
// Then: python3 ../forge-ux/uxcheck.py forge-work/ux/measure.json
// Exit codes: 0 measured; 2 bad usage, Playwright missing, or a page that did not load.

import { writeFileSync, mkdirSync } from 'node:fs';
import { createRequire } from 'node:module';
import { dirname, join } from 'node:path';

function findPlaywright() {
  for (const from of [import.meta.url, join(process.cwd(), 'uxmeasure.mjs')]) {
    for (const name of ['@playwright/test', 'playwright']) {
      try {
        return createRequire(from)(name);
      } catch (error) {
        if (error.code !== 'MODULE_NOT_FOUND') throw error;
      }
    }
  }
  console.error('Playwright is not installed here. Run this from e2e/, or: npm install --prefix forge-work/ux '
    + '@playwright/test, then cd forge-work/ux && npx playwright install chromium');
  return process.exit(2);
}

function parseArgs(argv) {
  const args = { paths: [], widths: [], state: undefined };
  const rest = [];
  for (let i = 0; i < argv.length; i += 1) {
    if (argv[i] === '--width') args.widths.push(Number(argv[(i += 1)]));
    else if (argv[i] === '--state') args.state = argv[(i += 1)];
    else if (argv[i] === '--help') rest.push('--help');
    else rest.push(argv[i]);
  }
  [args.base, args.out, ...args.paths] = rest;
  if (!args.base || !args.out || rest.includes('--help') || args.widths.some((w) => !(w > 0))) {
    console.error('Usage: node uxmeasure.mjs BASE OUT.json [PATH ...] [--width PX] [--state FILE]');
    process.exit(2);
  }
  if (!args.paths.length) args.paths = [''];
  if (!args.widths.length) args.widths = [1440, 390];
  return args;
}

// Runs inside the page. Only what is visible counts: no hidden, zero-size or transparent element.
function measure() {
  const H = window.innerHeight;
  const W = window.innerWidth;
  const seen = (el) => {
    const r = el.getBoundingClientRect();
    const s = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && Number(s.opacity) > 0.05;
  };
  const inFirst = (el) => {
    const r = el.getBoundingClientRect();
    return r.bottom > 0 && r.top < H && r.right > 0 && r.left < W;
  };
  const rgb = (text) => {
    const m = /rgba?\(([\d.]+),\s*([\d.]+),\s*([\d.]+)(?:,\s*([\d.]+))?/.exec(text || '');
    return m && (m[4] === undefined || Number(m[4]) > 0.2) ? [Number(m[1]), Number(m[2]), Number(m[3])] : null;
  };
  // A strong colour: saturated and not near white or black. Its family: the hue in 12 steps of 30 degrees.
  const hueOf = (c) => {
    if (!c) return null;
    const [r, g, b] = c.map((v) => v / 255);
    const max = Math.max(r, g, b);
    const min = Math.min(r, g, b);
    const light = (max + min) / 2;
    const sat = max === min ? 0 : (max - min) / (1 - Math.abs(2 * light - 1));
    if (sat < 0.35 || light < 0.12 || light > 0.92) return null;
    let h;
    if (max === r) h = ((g - b) / (max - min)) % 6;
    else if (max === g) h = (b - r) / (max - min) + 2;
    else h = (r - g) / (max - min) + 4;
    return Math.round(((h * 60 + 360) % 360) / 30) % 12;
  };
  const all = [...document.body.querySelectorAll('*')].filter(seen);
  const texts = all.filter((el) => [...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim()));
  const count = (values) => [...new Set(values)];
  const sizes = texts.map((el) => Math.round(parseFloat(getComputedStyle(el).fontSize)));
  const chars = {};
  texts.forEach((el, i) => {
    chars[sizes[i]] = (chars[sizes[i]] || 0) + el.textContent.trim().length;
  });
  const body = Number(Object.entries(chars).sort((a, b) => b[1] - a[1])[0]?.[0] || 0);
  const accents = new Set();
  for (const el of all) {
    const s = getComputedStyle(el);
    const colours = [s.backgroundColor];
    if (texts.includes(el)) colours.push(s.color);
    if (parseFloat(s.borderTopWidth) > 0) colours.push(s.borderTopColor);
    for (const c of colours) {
      const h = hueOf(rgb(c));
      if (h !== null) accents.add(h);
    }
  }
  const controls = all.filter((el) => el.matches('a[href], button, input:not([type=hidden]), select, textarea, [role=button]'));
  const filled = controls.filter((el) => el.matches('button, a, input[type=submit], [role=button]') && inFirst(el)
    && hueOf(rgb(getComputedStyle(el).backgroundColor)) !== null && el.textContent.trim().length > 0);
  const primary = filled.filter((el) => !filled.some((other) => other !== el && other.contains(el))); // a link in a button is one
  const nav = document.querySelector('nav') && seen(document.querySelector('nav'))
    ? document.querySelector('nav') : document.querySelector('header');
  const navLinks = nav ? [...nav.querySelectorAll('a[href], button')].filter(seen) : [];
  const boxes = all.filter((el) => {
    const s = getComputedStyle(el);
    return rgb(s.backgroundColor) || parseFloat(s.borderTopWidth) > 0;
  });
  const radii = count(boxes.map((el) => getComputedStyle(el).borderTopLeftRadius).filter((r) => r !== '0px'));
  const shadows = count(all.map((el) => getComputedStyle(el).boxShadow).filter((s) => s && s !== 'none'));
  const looping = document.getAnimations ? document.getAnimations().filter((a) => {
    const t = a.effect && a.effect.getTiming ? a.effect.getTiming() : {};
    return t.iterations === Infinity && a.playState === 'running' && a.effect.target && seen(a.effect.target)
      && !a.effect.target.closest('[aria-busy=true], [role=progressbar], [data-scene], canvas');
  }).length : 0;
  const ch = (el) => {
    const s = getComputedStyle(el);
    const probe = document.createElement('span');
    probe.textContent = '0';
    probe.style.font = s.font;
    document.body.appendChild(probe);
    const w = probe.getBoundingClientRect().width || 8;
    probe.remove();
    return Math.round(el.getBoundingClientRect().width / w);
  };
  const paragraphs = all.filter((el) => el.matches('p, li') && el.textContent.trim().length > 120);
  return {
    primary: primary.map((el) => el.textContent.trim().slice(0, 40)),
    nav: navLinks.length,
    clickable: controls.filter(inFirst).length,
    families: count(texts.map((el) => getComputedStyle(el).fontFamily.split(',')[0].replace(/["']/g, '').trim())),
    sizes: count(sizes).sort((a, b) => a - b),
    weights: count(texts.map((el) => Number(getComputedStyle(el).fontWeight))).sort((a, b) => a - b),
    body,
    accents: [...accents].map((h) => h * 30).sort((a, b) => a - b),
    radii: radii.slice(0, 20),
    shadows: shadows.length,
    looping,
    fields: all.filter((el) => el.matches('input:not([type=hidden]):not([type=submit]):not([type=button]), select, textarea')).length,
    longest: paragraphs.length ? Math.max(...paragraphs.map(ch)) : 0,
  };
}

const args = parseArgs(process.argv.slice(2));
const { chromium } = findPlaywright();
const browser = await chromium.launch();
const pages = [];
let failed = false;
for (const width of args.widths) {
  const context = await browser.newContext({ viewport: { width, height: width < 700 ? 844 : 900 },
    colorScheme: 'light', reducedMotion: 'no-preference', storageState: args.state });
  const page = await context.newPage();
  for (const path of args.paths) {
    const url = new URL(path || '', args.base).href;
    try {
      await page.goto(url, { waitUntil: 'networkidle', timeout: 60000 });
      await page.waitForTimeout(1500); // entrances end; what keeps moving after this loops
      pages.push({ path: path || '/', width, ...(await page.evaluate(measure)) });
      console.log(`measured ${path || '/'} at ${width}`);
    } catch (error) {
      console.error(`could not measure ${url} at ${width}: ${error.message.split('\n')[0]}`);
      failed = true;
    }
  }
  await context.close();
}
await browser.close();
mkdirSync(dirname(args.out), { recursive: true });
writeFileSync(args.out, `${JSON.stringify({ base: args.base, pages }, null, 2)}\n`);
console.log(`wrote ${args.out}: ${pages.length} page(s)`);
process.exit(failed ? 2 : 0);
