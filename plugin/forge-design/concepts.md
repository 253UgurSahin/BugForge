# Three concepts, then one choice

How forge-design finds a calm, modern look that suits this app, and lets the user pick it before
anything is built into the app. All three concepts are clean, simple and easy to use: they differ in
personality, never in how usable they are. Wild, experimental or 3D is not one of the three unless
the user picked look level 3. It runs after the level is known and before the brief, the
tokens or any change to the app. The stop for the user's choice holds in auto mode too: taste is
theirs, and a look is costly to undo.

## 1. Read the app's world first

A concept comes from what the app is about, never from a list of styles. Collect, in ten minutes,
from the app itself and the user's words (and for a clone: your recon, never the original's look):

- **What it is for, in one sentence**, and the moment someone opens it: where they are, what is in
  their hands, what they are about to do.
- **The things of its world**: materials, tools, places, weather, instruments, paperwork, rituals,
  sounds. An angling app: water at dawn, depth charts, a logbook, a float, permits, knots, scales.
  A bookkeeping app: ledgers, receipts, stamps, a desk lamp, month ends.
- **Its own words**: the names of its screens, the phrases its users use.
- **What it already has that is good**: a logo, a colour, photos, a tone of voice. Keep what is
  theirs; a redesign that throws away a brand the user likes has failed.
- **What every rival looks like**: what people in this field already know how to use (keep those
  patterns: Jakob's law), and what makes them all look alike (avoid that look).
- **The house style**, when the user gave one: what is kept and what is adapted
  (`../forge-ux/SKILL.md`, "A house style the user gives"). All three concepts start from it.

Write this down in `forge-work/design/world.md`, half a page. Every concept must point back to it.

## 2. Three calm concepts that really differ

Each concept is one idea from that world, carried quietly through everything: in the type, the
colour, the spacing and one small detail, never in decoration. Write for each:

| field | what it holds |
| --- | --- |
| name | two or three words from the app's world ("Chart table", "First light") |
| idea | one sentence a non-designer understands and could repeat |
| type | the heading face and the text face (open fonts), and why they fit the idea |
| colour | the neutrals, the one accent and where it is allowed; light, dark or both |
| shape and space | sharp or round, dense or airy, lines or surfaces |
| detail | the one small thing that makes it this app's (a rule line, a way of showing numbers, an icon style), calm at every level |
| the level in it | what the chosen level looks like in this idea; at level 3 only, which scene and what it becomes |
| notice first | what the user sees in the first second |

The three must differ on at least three of: personality of the type, temperature of the colour,
density, shape (sharp or round), lines or surfaces, the layout of the main screen. Two concepts that
are the same layout in other colours are one concept. All three stay within the rules every forge
screen follows (`../forge-ux/laws.md`): one typeface (a second for headings at most), one accent,
5 or 6 text sizes, one main button per screen, a short menu, plenty of space, familiar places for
the logo, the menu and the account. A concept that is exciting but busy is not a concept: it fails
the UX check below.

Only at look level 3 (3D) the hero has a scene: not "a 3D thing", but the idea made to move. Water
for an app about water, contour lines for an app about places, a field of points that settles into
the app's own data. Start from the scene kit (`../forge-design/scenes.md`) and change it until it
could only belong here. The screens below the hero stay as calm as at level 1.

None of the three may be the generic look (`../forge-design/review.md`, "The generic look").

## 3. Build three small previews, fast

Each concept becomes one page: `forge-work/design/concepts/a/index.html`, `b/index.html`,
`c/index.html`. A preview is real enough to judge and small enough to build in minutes:

- **The app's own main screen**, with its real words and real numbers: the first view of the
  landing page for a site, or the screen its users open most for an app. Never lorem ipsum. For
  the whole look on an app with data screens, also one small data panel (a number with its trend,
  a small chart) in the concept's style: the dashboards follow the concept the user picks.
- **Moving at the chosen level.** Levels 1 and 2: CSS and a little script, no 3D. Level 3: the
  scene, for real, with `three` installed into the concepts folder, also when the project has it
  (`npm install --prefix forge-work/design/concepts three`), never from a CDN: the server below
  serves that folder only, not the project's own node_modules. The scene's container holds an
  empty `<div data-scene-poster></div>`: the kit marks a scene only once it is live, and that
  child is how the check below sees one still loading and waits for it. A concept that changes a kit scene keeps its own copy next to its page (`a/scene.js`, which
  imports `../kit/stage.js`): a change in `kit/` changes all three.
- **The real fonts**, self-hosted in the concepts folder
  (`npm install --prefix forge-work/design/concepts @fontsource-variable/<name>`, or
  `@fontsource/<name>` when npm answers 404: no variable version, one file per weight;
  `../forge-design/fonts.md`), so the type is judged as it will be. No font CDN.
- **Both widths**: it must hold at 390px and at 1440px. A light and a dark theme when the concept
  has both: `?theme=light|dark` on the URL picks one, and without it the preview follows the
  system setting. It sets `data-theme` on its `<html>` and styles both themes from that, so the
  board switches it without a reload.
- One file each, its CSS and script inside it, about 300 lines; no build step.
- A preview never touches the app: nothing outside `forge-work/design/concepts/` changes.
- How long: about half an hour for the three at levels 1 and 2, about an hour at 3, where each
  scene is tuned until it belongs to the app. Say that in the plan.

Copy `../forge-design/concepts.example.html` to `forge-work/design/concepts/index.html` and replace
its JSON block with the three concepts (labels and `lang` in the user's language, and each
concept's own default `theme`). That page is the board: the three previews side by side, to open
large, on desktop and phone width, in light and dark.

**The server.** At level 3 the board needs one: a browser refuses module scripts from a
double-clicked file, so the 3D stays blank. Copy the kit files the previews use (next to
`../forge-design/scenes/lazy.js`) into `forge-work/design/concepts/kit/`: `depth.js` with
`depth.css` (tilting cards, stacked panels), `stage.js`, `glsl.js`, `lazy.js` and the scenes you
use. Give each preview the import map `{"imports": {"three":
"/node_modules/three/build/three.module.js"}}`, `import ... from "../kit/lazy.js"` and `import ...
from "../kit/depth.js"` with a link to `../kit/depth.css`. Each preview stays one page. Start it in the background on a free
port (`0` asks for one; on Linux put `setsid` before `nohup`, so it outlives the shell that
started it):

```bash
nohup python3 -u -m http.server --bind 127.0.0.1 0 -d forge-work/design/concepts > forge-work/design/concepts-server.log 2>&1 &
echo $! > forge-work/design/concepts-server.pid
cat forge-work/design/concepts-server.log    # Serving HTTP on 127.0.0.1 port 41234 ...
```

After the pick: `kill "$(cat forge-work/design/concepts-server.pid)"`. At levels 1 and 2 the board
also opens by double click; start the server all the same, for the checks below.

**Check before you show it**, through `http://127.0.0.1:<port>`: `node forge-work/design/shots.mjs
http://127.0.0.1:<port> forge-work/design/concepts/shots --overflow --scene-frames /a/ /b/ /c/`
(copied as `../forge-design/review.md` section 1 says; level 2: `--frames` in place of
`--scene-frames`; level 1, which asks for no motion: neither). It waits until each
scene is live (it sees one loading by its poster child), up to 2 minutes: without a GPU a preview
takes 20 to 40 seconds. Then `python3 ../forge-design/changed.py --moves
forge-work/design/concepts/shots/a-1440-s*.png` (level 2: `a-390-f[1-4].png`; level 1: no
`--moves`), and the same for b and c, must say each moves; no line "console" (an error in the page)
and no line "wide".

**The UX check**, before the user sees anything: copy `../forge-ux/uxmeasure.example.mjs` to
`forge-work/ux/uxmeasure.mjs`, run `node forge-work/ux/uxmeasure.mjs http://127.0.0.1:<port>
forge-work/ux/concepts.json /a/ /b/ /c/` and `python3 ../forge-ux/uxcheck.py
forge-work/ux/concepts.json --fail-on medium`. Exit 1: simplify that concept (fewer sizes, one
accent, one main button, a shorter menu) and measure again. A concept that cannot pass is replaced.

Its stills (`a-1440-light.png`, `a-390-dark.png`, ...) are the screenshots per concept, with the
detail the small board loses. Then the board itself: the same command with `--width 1440
--viewport-only --scene-frames /`, and its still `home-1440-light.png` (taken once all three are
live) copied to `forge-work/design/concepts/board.png`.

## 4. Show them and ask once

Tell the user, in their language, in this order:

1. How to open the board: with the server (at level 3), its
   address `http://127.0.0.1:<port>/`, never the file path, which shows no 3D; without one, the
   full path of `forge-work/design/concepts/index.html`. Give the command for their system
   (`open`, `xdg-open` or `start`) and open it for them when you can. Also give `board.png` and
   the stills per concept. If the address no longer opens when they come back, start the server
   again (the same command, a new port) and give the new address. Say that a click on a preview
   opens it large, where its scene follows their pointer.
2. The three, each in two lines: the letter and name, the idea, what they will notice first.
3. One question: "Which one: A, B or C, or a mix?" Nothing else. Do not recommend one unless they
   ask; if they ask, say which and why in one line.

Then stop and wait. A mix is a real answer ("B, with the colours of A"): restate it in one line in
your reply and go on; do not ask again.

## 5. After the choice

- Write the choice at the top of `forge-work/design/brief.md`: `Concept: B (Bridge at night), with
  the colours of A. The user said: "<their words>"`, then fill in the brief from that concept.
- Keep the concepts folder: it is the record of what was offered. It never ships (forge-work).
- From here the skill builds without more questions about taste. The brief decides.
