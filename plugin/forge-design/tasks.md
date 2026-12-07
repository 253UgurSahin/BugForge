# Tasks and layout first

How forge-design decides what each screen is for and where things sit, before any colour, font or
effect. It runs after the app is read and before the three concepts, for a new app and for the
user's own app. It writes `forge-work/design/ux.md` from the template `../forge-design/ux.md` and a
wireframe of the main screen, and ends with one question to the user.

Why this comes first: a look is the top layer of a product, and it rests on the layers below it:
who uses it and for what, which functions there are, how the screens connect, and what sits where
on a screen. A good look on a layout nobody designed is still hard to use. People forgive a pretty
app its small problems, never its big ones (the aesthetic-usability effect, Nielsen Norman Group),
and in a test they praise the look while they get stuck. So the layout is decided and approved on
its own, in grey, where nobody can mistake taste for use.

## The principles

| # | principle | what it means here |
| --- | --- | --- |
| 1 | Start from what people come to do | The top tasks decide the screens, their order and the main button. Not the app's world, its data model or its menu as it grew. |
| 2 | A few tasks are almost everything | Three to five tasks carry most visits. They get the space at the top; the long tail stays reachable but out of the way. |
| 3 | Familiar beats new | People spend most of their time in other apps and expect yours to work the same (Jakob's law). A tab bar, a list with a button, a form in one column: the known pattern wins unless the new one is clearly better. Familiar is not generic; the look makes it this app's own. |
| 4 | One screen, one job | Each screen has one job and one main button where the eye lands. Two jobs on one screen: two screens, or one clearly first. |
| 5 | Fewer choices, at the right moment | Every extra choice costs time (Hick's law). Show what most people need; put the rest behind "Meer opties", in a later step or under settings (progressive disclosure). |
| 6 | Group by meaning | Things that belong together sit together, with more space between groups than inside them; a long form goes in steps of a few fields. |
| 7 | The most important thing first | People scan the top and the left side first. The main task, its button and the newest or nearest item go there; never a large picture or slogan in front of them. |
| 8 | Fewer steps | Count the steps of each top task. Each step is one decision. A step that asks nothing new is cut. |
| 9 | Recognise, do not remember | What people need for a step is on screen: the client's name while choosing a time, the total while paying. Words with every icon. |
| 10 | Every route has a way back | The current place is marked, and every screen has a way back or home. |

## 1. Find the top tasks

No survey is needed to start; the app tells most of it. From:

- the user's own words about the app and who uses it;
- a new app: plan.md (its screens and flows) and, in clone mode, recon.md and features.csv;
- the user's own app: its routes and screens, the buttons and forms on them, its words, and what
  its data says is used most (counts per table, the most recent rows), never personal data in the
  report;
- the rivals' home pages read for world.md: what they all put first is what people expect.

List every task you find in the user's words ("book an appointment", not "create booking"), then
rank them by how often someone does them and how much it matters when it fails. Keep at most five
as top tasks; the rest is the long tail. Write the steps each one takes now (the user's own app) or
in the plan (a new app).

## 2. The screens and the navigation

- **One line per screen**, the most used first: its one job, its main button with its words
  (`../forge-design/plain.md` rule 1), what is first on it, how often it is opened.
- **The first screen** is the one that serves top task 1. A site's landing page may open with a
  header (see the header level), but the main button sits in it, above the fold at 390 and 1440.
- **The navigation** is a pattern people know: on a phone a tab bar at the bottom with at most five
  items or a "Menu" button that says so; on a desktop a sidebar or a top bar. Words with every icon,
  the current item marked, the long tail under one item.
- **The user's own app**: start from its screens and navigation as they are. Change the order, the
  grouping and where the main button sits as far as the top tasks need; never a route, a form field
  or what a button does (`../forge-design/steps/design.md`, Build, "What may change"). Note each
  move under `## Wireframe` with why.

## 3. The main flow

Write top task 1 step by step, from the screen where it starts to the confirmation, as the template
asks. Then, for each step: does it ask one new thing? Is what the person needs to decide on screen?
Does an error say what to do next to where it happened (`plain.md` rule 9)? Is the end confirmed in
words that repeat what happened (rule 11), with undo where it can be undone (rule 12)? Cut what fails.
For tasks 2 to 5 one line each is enough: where they start and how many steps.

## 4. The wireframe

One page, `forge-work/design/wireframe/index.html`: the main screen at 390 and 1440 wide, in
grey boxes and the app's real words and numbers. No colour but greys, the system font, no shadow,
no effect, no picture: only what sits where, how big, and what the buttons say. The navigation is
in it, and the main button. About 150 lines, its CSS inside it.

Serve and shoot it as the concept previews are (`../forge-design/concepts.md` section 3, with `-d
forge-work/design/wireframe`, its own log and pid file), with `--overflow`, into
`forge-work/design/wireframe/shots`, and stop the server. Copy the two stills of the page to
`wireframe-390.png` and `wireframe-1440.png` next to the page. Then:

- `python3 ../forge-check/plaincheck.py forge-work/design/wireframe/index.html` exits 0: the
  buttons name their action, no icon stands alone, every field has a label.
- Look at both stills: is the main button above the fold at 390 and at 1440? Is the first thing
  the eye meets the thing top task 1 needs? Would a newcomer of 75 say within 5 seconds what this
  screen is for and what to press? Fix the wireframe until all three are yes.

## 5. Show it and ask once

Tell the user, in their language, in this order:

1. The top tasks, one line each, the first in bold.
2. The screens in one line each, and the navigation in one line.
3. The two wireframe stills (their full paths), and what moved compared to the app as it is.
4. One question: "Klopt deze indeling? Zo ja, dan maak ik drie stijlen op deze indeling." (in
   English: "Is this layout right? If so, I will make three looks on it.")

Then stop and wait. This stop holds in auto mode: a look built on the wrong layout is the costliest
thing to undo. A change ("tasks 2 and 3 the other way round", "keep the menu at the top") is a real
answer: change ux.md and the wireframe, show the stills again in one line, and go on without asking
again. Write their words in `Approved:` at the top of ux.md.

## What the next steps do with it

- **The concepts** (`../forge-design/concepts.md`) all use this layout. They differ in how it looks,
  never in what sits where.
- **The brief** takes its `## Who and where` from ux.md.
- **The level**: effects never move, hide or delay what ux.md puts first (`../forge/levels.md`,
  "Task first").
- **The judge** (`../forge-design/review.md` section 2) gets the top tasks and does them on the
  screenshots: "Tasks" is one of its answers, and a no is fixed first.
