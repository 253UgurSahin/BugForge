# BugForge in one page

BugForge helps Claude build, check, improve and document a web app on your own computer. You say
what you want in your own words; Claude does the work, shows you the result and waits for your go.

![The gallery app at the calm level: a clean page with one main button](../examples/previews/level-1-still.webp)

## What it does

| you want to | you say | what happens |
| --- | --- | --- |
| build a new app from an idea | `/forge a booking app for my salon` | a plan, a calm design you pick from three, the app, tests, a security check, containers to run it |
| improve the app you have | `/forge improve this app` | one list of what to fix; you pick, Claude fixes each on a separate branch |
| give your app a new look | `/forge-design maak het mooier` | three calm designs to choose from, then the chosen one built into your app |
| make busy screens calm | `/forge-ux is dit te druk?` | each screen measured against the UX laws, then made calm |
| test it or check its safety | `/forge-check test` or `/forge-check secure` | the tests at the depth you pick, or a verdict: pass or fail |
| explain the app to others | `/forge-docs` | a one-page overview like this one, a user guide, and the technical docs |

## How it works

```mermaid
flowchart LR
  you([You]) -- say what you want --> claude[Claude]
  claude -- follows the steps of --> skills[BugForge skills]
  skills -- build and check --> app[Your app on your computer]
  claude -- shows the result and waits --> you
```

You stay in charge: after each step Claude shows what changed, with pictures, and continues only
when you say so. Say "run it all" and it goes on by itself; the security check still waits for you.

## Who can do what

| who | can |
| --- | --- |
| You | decide what is built, pick the design, say go or stop, merge and publish the result |
| Claude | read your project, write code and docs on a separate branch, run the checks, show the result |
| Nobody else | BugForge has no server: nothing is sent anywhere and nothing is published for you |

## Your data

Plans, reports and screenshots stay in the folder `forge-work` inside your project, which is never
committed or sent anywhere. Secrets in your project are never printed or copied. Websites you name
are only read, like a visitor would.

## How far it goes

Three levels for everything; with none named, Claude asks once.

| | 1 | 2 | 3 |
| --- | --- | --- | --- |
| how much it moves | **Calm**: clean and simple (most people pick this) | **Lively**: smooth motion, no 3D | **3D**: a 3D scene at the top |
| dashboard (only if you want one) | Simple | Standard | Rich |
| tests and security | Quick | Normal | Thorough |

## Questions

Read the [user guide](user-guide.md) for the steps, or the [README](../README.md) for everything.
Developers: the [architecture](architecture.md) and the [glossary](glossary.md).
