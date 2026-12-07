# Tasks and layout: {{app name}}

Approved: {{the user's words when they approved the layout, as they typed them | "not yet"}}
Date: {{YYYY-MM-DD}}

<!-- Replace every {{...}}, then delete this comment. This page comes before any colour, font or
     effect: it decides what each screen is for and where things sit, so that the three concepts
     only differ in how it looks. Write it from the app itself (its routes, screens, words, the
     plan or recon) and the user's words, as ../forge-design/tasks.md says. Short lines, the app's
     own words, no style. -->

## Who

- Who uses it, and in what moment: {{a salon owner between two clients, phone in one hand}}
- How often they come back: {{several times a day | weekly | once}}
- What they already know from other apps: {{a calendar, a booking list, WhatsApp}}

## Top tasks

The tasks people come to do, the most frequent first. At most five; the rest is a long tail.

| # | task, in the user's words | how often | screen where it starts | steps now |
| --- | --- | --- | --- | --- |
| 1 | {{book an appointment for a client}} | {{many times a day}} | {{Today}} | {{3}} |
| 2 | {{see who comes next}} | {{many times a day}} | {{Today}} | {{1}} |
| 3 | {{move or cancel an appointment}} | {{daily}} | {{Agenda}} | {{4}} |

The long tail (reachable, never in the way): {{settings, invoices, export, the team}}

## Screens

One line per screen, the most used first. Each screen has one job and one main button.

| screen | its one job | main button | what is first on it | how often |
| --- | --- | --- | --- | --- |
| {{Today}} | {{see and book today's appointments}} | {{Afspraak maken}} | {{the next appointment, then the list}} | {{every visit}} |
| {{Agenda}} | {{see a week, move an appointment}} | {{Afspraak maken}} | {{this week}} | {{daily}} |

## Navigation

- Pattern: {{a tab bar at the bottom on the phone and a sidebar from 1024px | a top bar}}, the
  pattern people know from {{the apps they already use}}
- Items, in order, with words: {{Vandaag, Agenda, Klanten, Instellingen}} (at most five)
- Where the long tail lives: {{under Instellingen | a "Meer" item}}
- The way back from every screen: {{the tab bar | a "Terug" link top left}}

## The main flow

Task 1, step by step, from the screen where it starts to the confirmation:

1. {{Today: press "Afspraak maken"}}
2. {{pick the client (search, or "Nieuwe klant")}}
3. {{pick the day and time; the free slots are shown}}
4. {{"Afspraak opslaan"; the confirmation repeats the day and time, with "Ongedaan maken"}}

What can go wrong on the way, and what the screen then says: {{the slot is taken: "Dit tijdstip is net bezet. Kies een ander tijdstip." next to the times}}

## Wireframe

- The main screen, grey boxes and real words, no colour, font or effect:
  `forge-work/design/wireframe/index.html`, shots `wireframe-390.png` and `wireframe-1440.png`
- Above the fold at 390 and at 1440: {{the main button and the start of the list}}
- What moved compared to the app as it is: {{none | the button from the bottom to the top, and why}}

## Fixed for the concepts

What all three concepts keep as it is here: the screens, their order on the screen, the main
button and its words, the navigation and its items. They differ in type, colour, shape, density
within the same order, and the character of the motion.
