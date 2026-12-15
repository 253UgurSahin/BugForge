# forge levels

How far a forge skill goes. Every domain has three levels, always in the same order: **1** is the
plainest, **2** the normal one, **3** the most. A level includes everything below it. The user picks
the level, by number or by name, in English or Dutch; no skill picks one for them, and none works at
a level that was not given. A level is a promise both ways: never less than it asks, and never more
(`../forge/rules.md` section 10).

- The data: `../forge/levels.json`, the one place for every name, alias, summary and requirement.
- The script: `../forge/level.py` shows the tables, records the choice and checks the work against it.
- The record: `forge-work/levels.json` in the user's project, written only by level.py.

Where this file and levels.json differ, levels.json is right.

## The short version

| domain | 1 | 2 | 3 |
| --- | --- | --- | --- |
| look | **Calm** (Rustig): clean, modern, simple | **Lively** (Levendig): calm, plus subtle motion | **3D**: a 3D scene and real depth |
| header | Calm | Lively | 3D, in the header only |
| dashboard | **Simple** (Eenvoudig) | **Standard** (Standaard) | **Rich** (Uitgebreid) |
| test | **Quick** (Snel) | **Normal** (Normaal) | **Thorough** (Grondig) |
| secure | Quick | Normal | Thorough |

Two rules sit above the tables:

- **3D is never a default.** Only look 3 and header 3 have it, and only when the user picks it by
  name or number. Levels 1 and 2 never use CSS 3D, WebGL or a scene, whatever a concept suggests.
- **A dashboard is never a default.** No dashboard is planned or built until the user says yes to
  "Do you want a dashboard?". Then its level is asked.

## look: how much the app moves

| level | name | Dutch | what the person sees | built with |
| --- | --- | --- | --- | --- |
| 1 | Calm | Rustig | One clean, modern, consistent design. Every button, link and field reacts to hover, focus and press. Things fade in and out. | CSS only |
| 2 | Lively | Levendig | + content arrives piece by piece, pages change with a transition, numbers count up, an outline shows while loading, messages and dialogs move in and out, things appear as you scroll, charts draw themselves. Still flat: no 3D. | CSS, View Transitions, the Web Animations API, scroll-driven animation |
| 3 | 3D | 3D | + a living 3D scene made for what this app is about, at the top of the first screen, light and depth that follow the pointer, cards and panels with real depth. The content stays as calm and readable as at level 1. | + Three.js (installed locally), the scene kit |

Also understood: subtle, subtiel, clean, strak, simple, simpel, eenvoudig, minimal, minimaal,
minimum, flat, plat (1); animated, geanimeerd, polished, verzorgd, netjes, expressive, expressief,
motion, beweging (2); 3 d, showpiece, pronkstuk, show piece, cinematic, cinematisch, film, filmisch,
4d, wow, max, maximal, maximaal, maximum (3).

- Levels 1 and 2 add no library. At level 3 Three.js is installed (through the app's own package
  manager, never a CDN), loaded only on the screens that use it and only when needed, with a still
  picture for weak devices, browsers without WebGL and people who asked for less motion.
- A scroll journey, custom shaders or a 3D data landscape are not a level: build them only when the
  user asks for that thing by name, on top of level 3.
- The look always follows the UX rules of `../forge-ux/SKILL.md`: motion and 3D sit behind the
  content and never make a screen busier, slower or harder to read.
- What the app's own code must hold at each level is counted by `../forge-design/motioncount.py`
  (`--level N`), so this domain has no evidence files.

### What each look level shows

A person who opens the first screen in its default theme and does nothing sees at 1440 and at 390
wide that it is more than the level below. A higher level keeps everything of the level below.

| level | the first screen at rest | big enough to see |
| --- | --- | --- |
| 1 Calm | one consistent design: its type, colours and spacing; every control looks like one | a focus ring 2px or more wide with 3:1 contrast; a hover and a press you see without looking for them |
| 2 Lively | + the screen arrives in steps, its numbers count up, an outline shows while data loads | its frames of the first second (`--frames`, f1 to f4) differ: `changed.py --moves` says it moves |
| 3 3D | + the 3D scene made for this app, moving by itself and turning toward the pointer; cards or panels with real depth | the scene at least a third of the screen's height at 1440 and its full width at 390; its scene frames differ; a lean toward the pointer of 6 degrees or more at a card's edge |

How to check it: the after shots in the default theme at rest, next to the before shots
(`python3 ../forge-design/changed.py --two-up OUT.png BEFORE.png AFTER.png`). At level 3 those stills
come from a run with motion on (`--scene-frames`): a plain run asks for reduced motion, where cards
lie flat and a scene shows its poster. The entrance frames prove motion only where f1 shows the page
fully drawn; else judge the entrance on its film (`--video`). Reduced motion keeps every part of the
screen: the poster in place of the scene, cards drawn flat.

## header: only the header

The header at the top of the first screen on its own: the effect lives there, the rest of the app
stays at the look's level. For "a nice 3D header, but calm everywhere else": `level.py set look 1`
and `level.py set header 3`. Not chosen: the header follows the look.

| level | name | Dutch | the header |
| --- | --- | --- | --- |
| 1 | Calm | Rustig | The app's name, one plain sentence that says what it does, and one big button for the main task. |
| 2 | Lively | Levendig | + the title, the sentence and the button arrive gently; a slow shift of colour or light that never pulls the eye from the button |
| 3 | 3D | 3D | + a living 3D scene behind the header, made for this app, that turns toward the pointer; a still picture for weak devices and less motion |

Also understood: subtle, subtiel, clean, strak, simple, simpel, eenvoudig, minimal, minimaal,
minimum, flat, plat (1); animated, geanimeerd, polished, verzorgd, netjes, expressive, expressief,
motion, beweging (2); 3 d, showpiece, pronkstuk, show piece, cinematic, cinematisch, film, filmisch,
4d, wow, max, maximal, maximaal, maximum (3).

The text, the button and the way in stay as plain as `../forge-design/plain.md` asks at every level.
The rest of the app is checked at the look's level; the header's scene by its own frames.

## dashboard

Only when the user said yes to a dashboard.

| level | name | Dutch | the dashboard |
| --- | --- | --- | --- |
| 1 | Simple | Eenvoudig | 3 to 5 numbers, one chart, one table. |
| 2 | Standard | Standaard | + each number as a tile with its change and a small trend line, 2 or 3 charts, a filter for the period, every state designed (loading, empty, error) |
| 3 | Rich | Uitgebreid | + charts that draw in and change shape between periods, a click through to the rows behind a number, comparison, a heat map, live refresh |

Also understood: calm, rustig, subtle, subtiel, clean, strak, simpel, minimal, minimaal, minimum,
flat, plat (1); normal, normaal, gewoon, basic, basis, levendig, animated, geanimeerd, polished,
verzorgd, netjes, expressive, expressief, motion, beweging (2); full, volledig, extensive, thorough,
grondig, deep, diep, exhaustive, uitputtend (3).

Never 3D charts, gauges or a control-room look: they read worse. A 3D data landscape
(`scenes/datascape.js`) only when the user asks for one by name.

## test

| level | name | Dutch | what is tested | the gate asks for |
| --- | --- | --- | --- | --- |
| 1 | Quick | Snel | The app starts, the main flow works once, no error in the console, every screen passes the plain check. Minutes. Only on its own, never as a forge phase. | nothing more |
| 2 | Normal | Normaal | + a test per user flow, unit tests for the logic that matters, the plain walk (a newcomer does the main tasks from screenshots), edge cases and cases that must fail, the walk (every page at 3 widths, light and dark: errors, links, accessibility, layout, speed), a second user cannot reach the first one's data | `forge-work/test/walk.json` |
| 3 | Thorough | Grondig | + the edge helpers on every form, the speed budget enforced, screenshots compared between rounds, offline and PWA, keyboard only, every route in every state, hostile and huge input (own app only), two tabs, time zones and summer time, slow networks, each spec run three times | an edge spec, `**/edge.spec.*` (`e2e/edge.spec.ts`, or beside the app's own Playwright specs; never in node_modules or a dot folder; `edge-config.spec.ts` is not it), and two rounds of screenshots, `forge-work/test/shots/r1/*.png` and `forge-work/test/shots/r2/*.png` |

Also understood: fast, vlug, smoke, minimal, minimaal, minimum (1); standard, standaard, gewoon,
basic, basis (2); deep, diep, uitgebreid, exhaustive, uitputtend, max, maximal, maximaal, maximum
(3).

The floor: inside a forge project testing never runs below level 2 (Normal). Quick is for a check on its own.

## secure

| level | name | Dutch | what is checked | the gate asks for |
| --- | --- | --- | --- | --- |
| 1 | Quick | Snel | Secrets and risky code (secretscan, codecheck), known holes in packages, headers, trackers. Only on its own, never as a forge phase. | nothing more |
| 2 | Normal | Normaal | + flowcheck, the supply chain with a parts list (SBOM), the framework checks, the AVG/GDPR list, the OWASP coverage table | `forge-work/sbom.json` |
| 3 | Thorough | Grondig | + the active probe and the two-user access check on the running app (own app only), semgrep when installed, the container checks, a threat model per entry point, an access matrix of every route against every role, abuse and rate-limit cases, the git history scanned for secrets, a licence review; each finding told as an attack story | `forge-work/security/probe.json` and `forge-work/security/authz.json` (the `--json` output of probe.py and authz.py; or a line in the report with the words `no running app` and why; for authz.json alone `no accounts at all` and why), `forge-work/security/threats.md` and `forge-work/security/access.md` |

Also understood: fast, vlug, smoke, minimal, minimaal, minimum (1); standard, standaard, gewoon,
basic, basis (2); deep, diep, uitgebreid, exhaustive, uitputtend, max, maximal, maximaal, maximum
(3).

The floor: inside a forge project (a `forge-work/state.json` is there) secure never runs below
level 2 (Normal). The line about no running app goes under `## Not checked` of security.md, the words first
and then the reason, for example `- probe.py and authz.py: no running app, the user runs no
containers on this machine`. An app with no sign-in anywhere: `- authz.py: no accounts at all, the
app keeps its data in the browser`; probe.py still runs, so its file is still asked for.

## How to give a level

A level in the user's request is recorded at once, with their own words: "rustig", "3D", "niveau 2",
"quick test", "grondig", "alles op 2". At once means right after you say the plan, before
you read the app or take a shot. Run level.py from the project root.

```
python3 ../forge/level.py set look 3d --said 'ik wil wel 3D'
python3 ../forge/level.py set test snel --said 'doe maar een snelle test'
python3 ../forge/level.py set all 2 --said 'alles op 2'
```

- The domain is `look`, `header`, `dashboard`, `test`, `secure`, or `all` for every domain at once.
- The level is 1 to 3, or a name or alias from the tables above, in any letter case. It is one
  scale, so a name of another domain counts as its number: `set all grondig` records 3 for every
  domain, which is 3D for the look. So `set all` with a 3 asks the user once more whether they
  really want 3D; with a no, `set look` to what they want.
- `--said` holds the user's own words, as they typed them. Without them, or with a placeholder,
  level.py refuses. Never record a level the user did not give, and never raise or lower one yourself.
- Setting one domain keeps the others. Setting a domain again replaces it: the user may change
  their mind at any time.
- Inside a forge project `set` raises a test or secure level 1 to 2, and prints a note. Tell the user.

## Reading and checking a level

- `python3 ../forge/level.py get look` prints the number and the name, such as `2 Lively`.
  Exit 1: no level chosen yet, so ask the question below; or secure or test is on record below its
  floor in a forge project, and the message gives the command that records it again.
- Scripts that need the level take `--level N` or `--level auto`. Auto reads the record; with no
  record they stop with exit 2 and "ask the user". There is never a silent default.
- The report of the work says which level it was done at, in exactly one line: `Level: 2` or
  `Level: 2 (Lively)`. The name, in English or Dutch, must be the one of that level.
- `python3 ../forge/level.py check secure --report forge-work/security.md` passes (exit 0) when a
  level is chosen, the report has that one line with the same level, the files in "the gate asks
  for" are there for that level and every level below it, and the floor holds. A file must hold
  something; links and node_modules do not count. Exit 1 names each thing that is missing and what
  to do about it: do the work. Never write a file only to pass, and never change the level yourself.
- The gate adds `--since` with the last go. A file in `forge-work/` from before it, such as the probe
  of the build's own security check or a walk from an earlier round, does not count: run that step
  again. The edge spec is the app's own code, so its age does not matter.
- The gate checks the look in each of its reports: `brief.md` (design), `build-log.md` (build),
  `motion.md` (motion), `launch.md` (launch) and, in improve mode, `redesign.md` and `motion.md`
  when the run picked that part. Motion, launch and an improve run that picked motion also count the
  app's motion with `../forge-design/motioncount.py`. From level 2 it asks for frames that move
  (`python3 ../forge/lookcheck.py moved`): a screen's entrance, f1 to f4 at 390, in motion, dashboard,
  launch and improve; and at look level 3 a scene's s1 to s6 at 1440.
- Exit 2 from any command: it could not run. Show the user the message as it is.

## The questions

No level in the request: ask, once, before the work starts, also in auto mode, because taste and
depth are the user's. Ask in the user's language (`--nl` for Dutch; `../forge/rules.md` section 8).
Keep it to one short message: the line, the table of `level.py show <domain>`, nothing more.

**Look.** Calm is offered as the default, because most people and companies want modern, clean
and simple. 3D is named as its own choice, never slipped in:

```text
How much should the app move? Most business apps use 1.

look: how much the app moves. 3D only when you pick it.
  1 Calm (Rustig)      Clean, modern and simple. Buttons, links and fields react when you point at them or press them. No 3D.
  2 Lively (Levendig)  + content glides in, pages change smoothly, numbers count up, things appear as you scroll. Still no 3D.
  3 3D                 + a living 3D scene made for this app at the top of the first screen, cards with real depth. Only when you ask.

Only a 3D header with calm screens? Say "look 1, header 3".
```

```text
Hoeveel moet de app bewegen? De meeste zakelijke apps kiezen 1.

look: hoeveel de app beweegt. 3D alleen als je het kiest.
  1 Rustig (Calm)      Strak, modern en simpel. Knoppen, links en velden reageren als je erop wijst of drukt. Geen 3D.
  2 Levendig (Lively)  + inhoud schuift in beeld, pagina's wisselen vloeiend, getallen tellen op, dingen verschijnen bij scrollen. Geen 3D.
  3 3D                 + een levende 3D-scene voor deze app bovenaan het eerste scherm, kaarten met echte diepte. Alleen als je erom vraagt.

Alleen een 3D-kop met rustige schermen? Zeg "look 1, kop 3".
```

**Dashboard.** First the yes or no, and only after a yes the level:

```text
Do you want a dashboard (key numbers and charts on the app's own data)? Yes or no.
Wil je een dashboard (kerncijfers en grafieken op de eigen data van de app)? Ja of nee.
```

A no: no dashboard anywhere; in `/forge` skip the dashboard phase with their words as the reason.
A yes: the table of `level.py show dashboard`, "How much should it show? 1, 2 or 3".

**Test and secure.** "How deep should I test? 1 Quick, 2 Normal or 3 Thorough." and the same for
the security check, with the table. Inside a forge project only 2 and 3 are offered.

`/forge` asks once at the start, only for what the request left open, in one message. Record the
request's own level first, then each answer with the user's words:

```text
Before I start, a few short questions. Answer with a number or a word.
1. How much should the app move? 1 Calm (most business apps), 2 Lively, 3 3D.
2. Do you want a dashboard? Yes or no.
3. Test and security: 2 Normal or 3 Thorough?
4. Which language should the app speak? (only when it is not clear)
```

```text
Voor ik begin, een paar korte vragen. Antwoord met een cijfer of een woord.
1. Hoeveel moet de app bewegen? 1 Rustig (de meeste zakelijke apps), 2 Levendig, 3 3D.
2. Wil je een dashboard? Ja of nee.
3. Testen en beveiliging: 2 Normaal of 3 Grondig?
4. In welke taal moet de app praten? (alleen als het niet duidelijk is)
```

## The record

`forge-work/levels.json`, one entry for each domain that has a level:

```json
{
  "look": {"level": 1, "said": "gewoon rustig en strak", "at": "2026-11-10T14:03:11+01:00"},
  "secure": {"level": 2, "said": "normaal", "at": "2026-11-10T14:03:40+01:00"}
}
```

Only level.py writes it: a temporary file next to it, then a rename. Never edit it by hand. level.py
never reads a levels.json that is a link and never writes into a forge-work that is a link. When
it says the record is damaged or linked, show the user the message and change nothing yourself.
