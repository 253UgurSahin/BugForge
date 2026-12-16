# A real run: `/forge-design dashboard` on a bakery app

This folder records one run of the forge-design skill, from this branch, on a small app. It is not a
mock-up: the skill's own steps file was followed step by step, its scripts ran, and its questions went
to the user. Everything in the app's data is made up (seed).

## The prompt

> /forge-design dashboard: ik ben bakker en wil 's ochtends om half zes in één oogopslag zien wat er
> vandaag besteld is en wat ik moet bakken. Simpel graag.

The prompt is in Dutch, so the screen is in Dutch. Files forge writes (code, the report) are in
English, as `../../../plugin/forge/rules.md` section 8 says.

## The app it ran on

The dashboard part changes an app that exists, so it needs one. There was none for this bakery, so a
small one was made first and committed on `main`, before the skill started: De Korenaar, a Django 5.2
app with SQLite. It has bakeries, staff (role `bakker` or `verkoop`), products, orders and order
lines; screens to sign in, list a day's orders and open one; a seed command; two tests. No dashboard.
That app is the first commit in [`git-log.txt`](git-log.txt).

## What the skill asked, and the answers

| step | the skill asked | the answer |
| --- | --- | --- |
| 1 | "How do you open the app, and at which address?" There was no app yet. | Make a small starter app first. |
| 2 | The level. Not asked: "Simpel graag." is level 1, recorded at once with `level.py set dashboard 1 --said "Simpel graag."` | |
| 3.2 | "Voor jou als bakker, om half zes aan de werkbank: wat er vandaag besteld is en wat je moet bakken. Klopt dat, of is het ook voor de verkoop?" | "Ook voor de verkoop." |

The second answer changed the dashboard. The shop staff look during the day, so "Nog af te halen" (orders
still to hand out) and "Afhalen per uur" (when the counter gets busy) became numbers. Revenue was left
out: neither reader decides anything on it at 05:30 or at the counter (`## Left` in the report).

## What the skill did, step by step

1. **What serves the address**: Django's dev server at 127.0.0.1:8000, on `main`, no service worker.
   `gitguard.py` refused `main`, so the work went to the branch `forge/dashboard`.
2. **Before shots** of `/vandaag/` (still a 404) and the order list, signed in as the seed user `bakker`.
3. **Numbers** written down with definition, source, unit, period and comparison; `dashcheck.py` passed.
4. **Layout and charts** from the reference: calm density, three tiles, columns per pickup hour and the baking list.
5. **Colours**: the app had no tokens, so `tokens.json` was made from its own CSS variables, with chart
   roles only. `contrast.py` caught a problem: the light bars were 2.5:1. They became a `chart-2` role at 3.45:1.
6. **Build**: the queries in `bakery/stats.py`, always scoped to the reader's bakery, with tests for a second
   bakery, a bakery id in the address, a signed-out visitor, a failing panel and an empty day.
7. **Every state**: a fixture on a copy of the app with its own SQLite file: a 60-character product name,
   1,234 pieces and a bakery with no orders. It found that the new menu item pushed the header off a phone
   screen. That was fixed, and the copy was deleted.
8. **Proof**: after shots, `changed.py` says VISIBLE CHANGE, there are no console errors for `bakker` and
   `verkoop`, and `uxcheck.py` finds nothing.
9. **Checks and commits**: `dashcheck`, `dashbuilt`, `contrast`, `level.py check` and `secretscan` pass. First
   commit: the queries and their tests. Second commit: `build: dashboard`.

## Before and after

![Before: /vandaag/ did not exist. After: three numbers, pickups per hour and the baking list](app/forge-work/dashboard/before-after-1440.webp)

| phone, 390px | a long name and a big number | a day without orders |
| --- | --- | --- |
| ![The dashboard on a phone](app/forge-work/dashboard/after-390.webp) | ![A 60-character product name wraps; 1,234 pieces fit](app/forge-work/dashboard/fixture-extremes-390.webp) | ![Empty states that say what happens next](app/forge-work/dashboard/fixture-empty-1440.webp) |

## What did not go to plan, said plainly

- **Version.** The plugin installed in the session was still the old five-level version, so the run used
  the skill files of this branch (`plugin/forge-design`).
- **A flaky test in the starter app.** It looked for the letter "X" on the page, and the random CSRF
  token sometimes holds an X. Rule 7 says to fix the cause without weakening the test, so the test now
  looks for a customer name that only the other bakery has.
- **The order of two steps.** `testdb.py` (may the tests empty a database?) ran after the first test run
  instead of before. The answer was "safe": Django's test runner makes its own test database.
- **Found, not fixed.** The order list was already wider than a phone before the run. That is outside the
  dashboard, so it is listed under "For you" in the report.
- **Seed data.** Every order of today is "open", so "Nog af te halen" equals the day's total in the demo.

## Files

- [`app/`](app/): the app at the end of the run. The dashboard is in `bakery/stats.py`, `bakery/views.py`
  (`today`), `bakery/templates/bakery/today.html` and `bakery/static/bakery/today.css`.
- [`app/forge-work/dashboard.md`](app/forge-work/dashboard.md): the skill's report: level, audience, numbers,
  layout, charts, states, built and checks.
- [`app/forge-work/levels.json`](app/forge-work/levels.json): the level with the user's own words.
- [`git-log.txt`](git-log.txt): the three commits.

To run it yourself, from `app/`:

```bash
python3 -m venv .venv && .venv/bin/pip install "django==5.2.*"
.venv/bin/python manage.py migrate && .venv/bin/python manage.py seed
.venv/bin/python manage.py runserver 8000
```

Then sign in at http://127.0.0.1:8000 as `bakker` or `verkoop`, password `korenaar-demo`, and click **Vandaag**.
