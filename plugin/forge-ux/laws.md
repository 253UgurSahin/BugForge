# UX laws as rules

The laws and principles every forge screen follows, each turned into a rule you can check. Sources:
lawsofux.com, the Decision Lab on the paradox of choice, Figma's UI design principles, UX Academy and
the UX Design Institute (read December 2026; summarised in our own words). A number is a heuristic,
not a law of nature: break one only for a reason the user agrees to, and write it down.

**The one test above all:** within 5 seconds, can a newcomer say what this screen is for and what to
press? (`../forge-design/plain.md`)

## Fewer choices, one clear way

| law | what it means | the rule | checked by |
| --- | --- | --- | --- |
| Hick's law | more choices, slower decisions | at most 7 items in the main menu; one decision per step of a flow | uxcheck `short-menu`, `few-choices` |
| Paradox of choice | too many options stall people or leave them unhappy | show 3 to 5 options first, a labelled default ("Recommended"), "Show all" or a filter for the rest; search from about 10 items | uxcheck `few-choices`, review |
| Miller's law | people hold about 7 things in mind | groups of at most 7; long lists split under headings | review |
| Occam's razor | the simplest design that works wins | remove every element that does not serve the screen's one task | review |
| Pareto principle | most use comes from a few features | the 3 to 5 most used actions visible without a menu; the rest one level down | review |
| Tesler's law | complexity has to live somewhere | the app carries it, not the user: format dates, card and phone numbers for them, pick sensible defaults | review, plain walk |
| Cognitive load | every extra thing costs attention | one main task per screen; at most about 7 fields per step | uxcheck `short-form`, plaincheck `long_form` |

## Where the eye goes

| law | what it means | the rule | checked by |
| --- | --- | --- | --- |
| Von Restorff | the one thing that differs is remembered | one filled, accent-coloured button per screen; others outlined or links | uxcheck `one-primary` |
| Selective attention | people see only what serves their goal | one accent colour, kept for the main action and the current place; red and green only for errors and success | uxcheck `one-accent`, contrast.py |
| Visual hierarchy | size, weight and space say what matters | one H1 per screen; the main action or number is the largest or boldest thing near the top | review |
| Serial position | first and last items stick | the most important item first (or last) in a list of 5 or more | review |
| Fitts's law | big, near targets are faster | the main button large (44px high or more) and where the eye lands after reading | walk `small_targets` |

## Looks like one product

| law | what it means | the rule | checked by |
| --- | --- | --- | --- |
| Jakob's law | people expect what other apps do | standard places: logo top left (links home), main menu on top or on the left, account top right, search where people look for it; standard words: Settings, Sign out, Search | review |
| Mental model | people bring how they think it works | the user's words for things, never the database's (plain.md) | plaincheck `jargon` |
| Consistency | the same thing looks and works the same | one button component with a few variants, one type scale, one set of radii and shadows, from tokens.json | uxcheck `type-scale`, `one-type-family`, `few-weights`, `few-radii`, `few-shadows` |
| Similarity | alike things read as a group | controls that do the same share colour and shape; one icon style (outline or filled) | uxcheck, review |
| Proximity | near things belong together | a label closer to its field than to the next field; more space between groups than inside them | review |
| Common region | a shared box makes a group | related fields and actions in one card or section, never one card per field | review |
| Prägnanz | people read the simplest shape | plain shapes, few lines and borders; no decoration that has to be decoded | review |
| Aesthetic-usability | a tidy screen feels easier | alignment to one grid and one left edge per column; generous white space | uxcheck, review |

## Feedback, speed and control

| law | what it means | the rule | checked by |
| --- | --- | --- | --- |
| Doherty threshold | under 400 ms feels instant | every action answers within 400 ms; past that a skeleton or a "Saving..." | walk (speed) |
| Feedback | people need to know it worked | every submit has a pending state and a result in words; an error says how to fix it, next to the field | plain walk |
| User control | mistakes must be cheap | undo for what can be undone; a confirm step only for what cannot | review |
| Flow | focus breaks easily | nothing keeps moving after the page has loaded; no pop-up or toast in the middle of typing | uxcheck `no-endless-motion` |
| Goal-gradient, Zeigarnik | people finish what shows progress | a flow of steps says "Step 2 of 3"; an unfinished task can be picked up again | review |
| Peak-end rule | people remember the best moment and the end | the last screen of a flow says what happened and what comes next | plain walk |
| Postel's law | accept loosely, show strictly | accept spaces and dashes in phone numbers, IBANs and postcodes; show one format | edge tests |
| Paradox of the active user | nobody reads the manual first | an empty screen has one button for the first step; no "read this first" wall | plain walk |

## Readability and access

- Body text 16 to 18px, line height 1.5, lines of about 65 to 75 characters (uxcheck `body-size`,
  `line-length`).
- WCAG 2.2 AA: contrast (contrast.py), keyboard reachable with a visible focus ring, targets at least
  24px (44px for main controls), colour never the only signal.
- Progressive disclosure: advanced options behind "More options" or "Advanced", never on the first
  screen of a flow.

## Where the rules disagree

- **Fewer options or better options?** Hick's law says cut; the paradox of choice research is mixed
  and favours ordering, grouping and a recommended default over deleting what people need. Rule: keep
  what is needed, show the few common ones first, and put the rest one step away.
- **Polish or usability?** A screen must work first; polish multiplies a usable screen and never
  rescues a confusing one. A look that breaks a rule here is changed, however good it looks.
- **Target size:** 24px is the WCAG floor; 44px is the size for main controls and touch.
