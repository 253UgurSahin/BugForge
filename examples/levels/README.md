# Tidewatch: one app at the three look levels

Tidewatch is a made-up passage planner for small boats. Each folder is the same page; only how much
it moves changes. The levels are those of forge-design (`../../plugin/forge/levels.md`).

| folder | level | what it adds | files |
| --- | --- | --- | --- |
| `1/` | 1 Calm, the usual choice | buttons, links, fields and cards answer hover, focus and press with a short fade | `1/level.css` |
| `2/` | 2 Lively, still no 3D | the first screen arrives in steps, figures count up, the tide line draws itself, sections rise in once as they scroll into view, the dialog and the note move in and out, a fade between pages | `2/level.css`, `2/level.js` |
| `3/` | 3 3D, only when you ask | a living 3D chart of the sea floor behind the header (the kit's `contour.js` in its tilted view), passage cards that lean toward the pointer (`depth.js`), a "Pause motion" switch, a still poster per theme and shape | `3/level.css`, `3/level.js`, `3/poster-*.webp` |

Each level loads the files of the levels below it first, so it keeps everything they do.
`shared/` holds what every level uses: `tokens.css`, `base.css`, `app.js` and the font with its
licence. Open them with `python3 examples/serve.py` from the root of the BugForge repo.

Never a level, only on request: a scroll journey through a scene, custom shaders, particles on live
data, a 3D data landscape. The kit has them (`../scenes/`); forge-design builds one only when the user
asks for it by name.

## Calm by design

The page passes `forge-ux`'s check (`../../plugin/forge-ux/uxcheck.py --fail-on low`) at 1440 and
390 wide, at every level:

| rule | Tidewatch |
| --- | --- |
| one main button per screen | "Plan a passage"; the rest are outlined buttons or links |
| a short menu | 4 items |
| one typeface | Instrument Sans (SIL Open Font License 1.1), figures tabular |
| a few text sizes | 14, 16, 20, 28 and 34 to 44 px |
| a few weights | 400 for text, 600 for headings, figures and buttons |
| one accent | sea blue `--color-accent`: the main action, the safe window, links and focus |
| a few corners and shadows | 8 and 12 px; one card shadow, one for what floats |
| nothing that keeps moving | every movement ends; only the 3D scene of level 3 lives, and it pauses |

Light and dark come from the same tokens (`shared/tokens.css`); the theme switch is remembered and
follows the system until it is used.

## How the motion is checked

```bash
python3 plugin/forge-design/motioncount.py examples/levels/1 examples/levels/shared --level 1
python3 plugin/forge-design/motioncount.py examples/levels/1 examples/levels/2 examples/levels/shared --level 2
python3 plugin/forge-design/motioncount.py examples/levels/1 examples/levels/2 examples/levels/3 examples/levels/shared --level 3
```

Reduced motion: every movement becomes an instant change (`shared/base.css`), the scene shows its
poster, the cards lie flat and the switch is hidden.

Everything on the page is made up: the app, the harbour data, the numbers.
