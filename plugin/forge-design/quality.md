# The craft floor

What every screen holds before anyone calls it designed, at every level. Level is about motion; this is
about quality, and it is not optional. The judge of `../forge-design/review.md` checks it screen by screen.
The app's own taste and the brief decide the style; a brief may break one line only by saying why.

## 1. Think before pixels

- **Each screen answers one question** for one person in one moment. Write it down first ("which booking is
  next?"). Whatever does not help answer it moves down, folds away or goes.
- **Content first, with real data.** Lay the screen out with the app's true values, the longest name, zero
  rows, one row and a thousand. A layout that only works with three tidy cards is not finished.
- **Pick the form from the data.** Compare rows: a table. Scan by time: a timeline or calendar. Act on one
  thing: a detail view. Cards only when items are few, different in kind and looked at one by one. A grid of
  equal cards is what happens when nothing was decided.
- **Show the next step, not every option.** One primary action per screen; the rest is quieter or one click
  away. Defaults filled in, choices remembered.

## 2. Hierarchy and space

- Squint at the screenshot: the first thing seen is the answer to the screen's question, the second the main
  action. If two things shout, turn one down.
- At most three text levels in one block. Size, weight and muted colour do the work before boxes and colour.
- Space groups: clearly more between groups (24 to 48px) than inside them (4 to 12px). Steps of 4 or 8 only.
- A border, a background or space: one of the three per group, not all. No card inside a card.
- One left edge per column; numbers right-aligned with tabular figures; labels near their values.

## 3. Type and colour

- Text 16px or larger (18px for reading), dense tables 14px at least. Line height 1.4 to 1.6, headings 1.1
  to 1.25. Lines of 45 to 80 characters: a full-width paragraph on a wide screen is a fault.
- A scale with real jumps (for example 14, 16, 20, 28, 40), two weights or three.
- Neutrals do almost all the work. One accent, on the primary action and the current state. Red, orange and
  green only mean something. Colour never carries a meaning alone.

## 4. Behaviour

- Every list, form and panel has its loading, empty, error and full state designed. The empty state says what
  this is and gives the first action; the error says what happened and what to do, next to where it happened.
- Anything slower than 300ms shows progress without the layout jumping. Saving keeps what was typed.
- Destructive actions can be undone, or ask with the thing's name.
- Forms: a label above each field, the right keyboard and autocomplete, validation when a field is left.
- At 390px every button, link and field a finger uses is at least 44 by 44px, also the small ones in a list row.
- At 390px it is designed again, not shrunk: the main action within thumb reach, no sideways scroll, tables
  become rows that still compare.

## 5. The bar

Open the reference stills of `forge-work/design/references.md` next to yours. Ask of each screen: would the
people who made those ship this? Name what theirs does that yours does not (a clearer first thing, calmer
alignment, better empty state, real density) and fix that. Learn the principle; never copy the pixels, colours,
words or art.
