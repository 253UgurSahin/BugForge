# Plan: {{the user's name for the app, or a working name: never the original's}}

Profile: {{laravel | django | next | static | other}}
PWA: {{yes | no}}
Mode: {{clone | idea}}
Date: {{YYYY-MM-DD}}
Look: {{4 Showpiece}}; dashboard: {{3 Expressive | none: no data screens}}. The concept is chosen in /forge-design design.

<!-- Replace every {{...}}, then delete this comment. Profile and PWA: the label plus exactly one
     word from its list, at the start of the line. The forge gate reads them. Look: what
     `python3 ../forge/level.py get look` prints, and `get dashboard` for the dashboard (rules.md
     section 10). The plan names no style. Keep it short: every fact once, and delete a line or
     section that does not apply instead of writing n/a. TO-FILL is no answer for where it runs,
     the backup or who keeps it running: propose each with its price. -->

## For you

{{The user's language, no jargon, at most eight lines: what you get; cost per month and per year, server and domain from a provider's page; what you do; who installs it and keeps it running; what you decide}}

Buy or build: {{what already does this job, its price from its own page, and why build anyway; from study.md}}

## Stack

{{One line for each part the app has, with its version (checked YYYY-MM-DD): language and framework, database, login, styling, tests, email, jobs, payments, 3D scene}}

Runs here: {{what envcheck.py found that the app needs; what to install or start first, or nothing}}
Runs live: {{where; how HTTPS gets there; backups: how often, the named place off the premises, how a restore is tried; who notices when it stops; who installs, updates and restores it, in hours a month}}

## Screens and flows

{{Clone mode: "In recon.md", plus only what this plan adds, numbered on from recon's last ID.}}

| ID | screen | route | who | what they do there | states |
| --- | --- | --- | --- | --- | --- |
| {{S01}} | {{book an appointment}} | {{/book}} | {{anyone}} | {{pick a time, pay}} | {{empty, filled, error}} |

{{F01 book an appointment: S01 > S02 > S03, 4 clicks. Edge: slot taken meanwhile, payment fails, back button on the bank page.}}

## Data

{{One line per table: `bookings`: customer, starts_at, ends_at, note?, status (new, done, cancelled), price_cents. Customer deleted: customer emptied, row kept 7 years. A ? field may be empty. Static: the stored shape.}}

Rules the database enforces:
- {{no double booking: the method from profiles.md for this database}}

## Actions

Everything that changes data, sends something, serves a private file, runs on a schedule or receives a webhook.

| action | route or schedule (UTC) | who may | what happens, and on failure |
| --- | --- | --- | --- |
| {{cancel a booking}} | {{POST /bookings/:id/cancel}} | {{the booker, own only}} | {{refund by the rule, mail both; the refund is retried}} |
| {{remind the day before}} | {{every day 07:00}} | {{the scheduler}} | {{mail; tried again next run, never twice}} |

## Auth and roles

- Accounts: {{anyone signs up | only staff make them | none}}; {{how logging in and getting back in works}}
- Roles: {{none | owner, admin, member}}. Access check: {{the one function or policy}}
- Account deletion and data export: {{how, and what tax law makes you keep}}

## Payments

{{None, or the lines below.}}
- Money goes to: {{the user's own Stripe account}}
- What is paid for: {{...}}; {{one-off | subscription | deposit}}; prices in EUR incl. VAT: {{...}}
- Cancelling, refunds and no-shows: {{deadline, full or partial, who starts it}}
- How: {{Stripe Checkout with iDEAL in test mode, webhook at /stripe/webhook | Payment Links (static)}}

## The parts that bite

{{Only those this app has, a line each: time zones, webhooks twice or out of order, two people at once, a slot held during payment, uploads, rate limits, the PWA rules.}}

## Build order

1. Vertical slice: {{the core loop end to end: its screens, tables and actions}}
2. Must-haves: {{..., each must C-ID row next to the feature it changes}}
3. Should-haves, could-haves, fixes from compare: {{...}}

Not building: {{rows with clone=skip, and why; or nothing}}

## Decisions log

| date | decision | why, and what would change it | instead of |
| --- | --- | --- | --- |
| {{YYYY-MM-DD}} | {{Django}} | {{runs here today, the maintainer knows Python}} | {{Laravel: no database server for it here}} |
