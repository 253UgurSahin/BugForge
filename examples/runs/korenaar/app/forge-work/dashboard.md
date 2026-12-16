Level: 1 (Simple)
Served: Django dev server (`manage.py runserver`, reloads by itself) at http://127.0.0.1:8000, from /tmp/claude-0/s/065622062698/scratchpad/run, branch forge/dashboard (was main); no service worker.

The request: "dashboard: ik ben bakker en wil 's ochtends om half zes in één oogopslag zien wat er vandaag besteld is en wat ik moet bakken. Simpel graag."

## Audience

- Reader: the baker and the shop staff of one bakery (roles `bakker` and `verkoop`), each seeing only their own bakery's orders. The user's answer to "Klopt dat, of is het ook voor de verkoop?": "Ook voor de verkoop."
- Moment: the baker at 05:30 at the workbench, before the ovens; the shop during the day, at the counter.
- Decisions: what goes in the oven first and how much of it; when the counter gets busy; how many orders are still to be handed out.
- Screen: new, `/vandaag/`, linked from the menu. The order list (`/`) shows single orders, no totals; it stays as it is.

## Numbers

| number | definition | source | unit | period | compared with | form |
| --- | --- | --- | --- | --- | --- | --- |
| Bestellingen vandaag | orders to pick up today, cancelled ones left out | `Order` where bakery = the reader's, pickup_date = today, status != geannuleerd; count (seed rows in development) | orders | today, Europe/Amsterdam | the same weekday last week | tile |
| Stuks te bakken | sum of the quantities on those orders | `OrderLine` of those orders, sum(quantity) (seed rows in development) | pieces | today, Europe/Amsterdam | - (the baking list below splits it per product) | tile + table per product, by ready time |
| Nog af te halen | orders of today still open | `Order` as above, status = open; count (seed rows in development) | orders | today, now | out of today's orders | tile |
| Afhalen per uur | today's orders per pickup hour | `Order` as above, grouped by the hour of pickup_time (seed rows in development) | orders | today, 06:00 to 17:00 | - (one day, the busy hour is the point) | columns |

## Left

- Revenue (omzet): neither reader decides anything on it at 05:30 or at the counter; it stays on each order (`/bestelling/<id>/`).

## Layout

- Reading order: three tiles (orders, pieces, still to hand out), then the chart (span 7) and the baking list (span 5) side by side, so all of it fits on one screen at 1440x900 without scrolling.
- Density: calm. Page gap 24, panel padding 24, tile value 36px bold, body and table text 16, a soft shadow, no border.
- Responsive: under 860px the panels stack in reading order; under 420px the tiles go in two columns and the chart is 220px high. The order list keeps its own layout.
- Theme: light only, as the app has no dark theme (forge adds none in the dashboard part).

## Charts

- Bestellingen vandaag, Stuks te bakken, Nog af te halen: one number each, the comparison as words ("evenveel als vorige woensdag"), no arrow and no colour: more orders are more work for the baker and good news for the shop, so the screen does not call it better or worse.
- Afhalen per uur: columns from zero, one per hour 06 to 17, the count on each column, the busiest hour in the full brand colour and named in the panel head. Columns, as the hours are separate slots and the reader looks for the peak. "Toon als tabel" under it.
- Wat te bakken: a table, earliest out of the oven first, numbers right-aligned in tabular figures. A list to work through, not a chart.

## States

- loading: none to design; the server renders the page whole, in one response (measured locally well under 100 ms).
- empty: tiles show 0; the chart says "Nog geen bestellingen voor vandaag. Ze verschijnen hier zodra ze binnenkomen."; the list says "Nog niets te bakken". Checked with a fixture (a bakery without orders today) at 390 and 1440, and by a test.
- error: each panel loads on its own; a failed query shows "... kon niet laden. Probeer opnieuw." in that panel and the others still show (test `test_a_panel_that_fails_says_so_and_the_others_still_show`).
- partial: the day is not over; the head says "Bijgewerkt om HH:MM", the tiles count today's orders as they stand.
- stale: the time of the last load is in the head; the page is live on each load, no cache.
- extreme values and long labels: a 60-character product name and an order of 1,234 pieces (a fixture on a copy of the app with its own SQLite file, deleted after): the name wraps in the list, 1493 fits its tile, nothing scrolls sideways at 390.
- time zones: days are cut by `timezone.localdate()` in Europe/Amsterdam; pickup dates are dates, so no UTC edge.

## Built

| item | where | how |
| --- | --- | --- |
| numbers | bakery/templates/bakery/today.html:12 | three tiles from `stats.tiles`, scoped to the reader's bakery (bakery/stats.py:18) |
| chart | bakery/templates/bakery/today.html:45 | columns per pickup hour in inline SVG, labels in HTML, from `stats.per_hour` (bakery/stats.py:29) |
| table | bakery/templates/bakery/today.html:82 | the baking list from `stats.to_bake` (bakery/stats.py:38) |
| menu | bakery/templates/bakery/base.html:16 | "Vandaag" in the app's own menu |
| fade in | bakery/static/bakery/today.css:52 | the level's one motion, off under reduced motion |

## Checks

- dashcheck.py --level auto: exit 0, 4 numbers, no findings
- dashbuilt.py --level auto: exit 0, 3 of 3 items of level 1 built
- contrast.py forge-work/design/tokens.json: exit 0, 9 pairs, chart-1 and chart-2 included
- level.py check dashboard: PASS, Level 1 (Simple)
- tests: 9 of 9 pass, 6 runs in a row; the second-user tests: another bakery sees its own totals only, a bakery id in the address changes nothing, signed out gets the sign-in page
- testdb.py: Django makes its own test database; run after the first test run instead of before it (the order slipped; the answer was safe)
- changed.py before/after: VISIBLE CHANGE on vandaag at 390 and 1440 (85% and 77%); the order list at 1440 only gets the menu item (0.1%), at 390 its header now wraps (22%)
- console: no errors on /vandaag/ for bakker and for verkoop (signin.mjs)
- fixture at 390 and 1440: extremes and empty both fit; the long name first pushed the header sideways at 390, fixed by letting the header wrap
- uxcheck.py --fail-on low: 0 findings at 390 and 1440
- secretscan.py: PASS; 8 medium, the password of throwaway users in bakery/tests.py (test database only)
- Pictures: forge-work/dashboard/before, after, fixture; side by side: forge-work/dashboard/vandaag-before-after.png

## For you

- Found, not fixed (outside the dashboard): the order list (`/`) is wider than a phone at 390px, its table scrolls the page sideways. Worth a `/forge-check test` finding.
- The seed data marks every order of today as open, also those whose pickup time has passed, so "Nog af te halen" equals "Bestellingen vandaag" in the demo.
