# The craft floor

What every screen holds before anyone calls it designed, at every level. Level is about motion; this is
about quality, and it is not optional. The judge of `../forge-design/review.md` checks it screen by screen.
The app's own taste and the brief decide the style; a brief may break one line only by saying why.

## 0. It is this app's, and that tells something

Level is how much moves. It is never how much design there is: a level 1 screen is as much designed as any.
First say which screen it is. A **working screen** is one someone does a job on, often daily. A **visitor
screen** is where someone decides whether they want this: a home page, a product, a class, a menu. Designing the
second like the first gives a catalogue nobody wants, and the first like the second a screen nobody can work on.

A working screen looks like good business software of today: calm and exact. The app's name, its one accent and
its own words are identity enough; sections 1 to 6 are the whole of its craft. The rest of this section, and the
picture, are for visitor screens and the login.

On a visitor screen:

- The subject of the first view is the thing itself, what they will make, eat, wear or get: large, with light and
  material, warm. The owner's photo, or until there is one a strong free
  photo or a lit render of it ("The picture" below). A diagram, a
  cross-section, a table or a list explains; it is never the hero. At 1440 by 900 the start of what is on offer
  (the next dates, the prices) shows under it.
- The headline says what they get to do or have, in their words. Date, price and places sit quietly by the button.
- One composition with air, not a page ruled into boxes. A mark, and a name that could be the real one (never
  "The pottery studio"), also when both are working ones.
- The first phone screen holds the thing, that sentence and the button. The list comes after.

Two ways to fail: **bare** (white, thin lines, a narrow column, a form any office could have) and **dressed up**
(wallpaper, tilted cards, props that push the work down). What lies between is identity that carries information:

- Cover the name. A stranger can still say what kind of business this is and can point at one thing they have not
  seen elsewhere. That thing shows something true (a state, a time, what is left, what it will become), comes
  from the app's world, is understood at first sight by the person it is for, and comes back on at least three
  screens or states. Decoration does not count.
- One fact blown up into a poster (a giant number or plate) is not a picture.
- The name is set as a mark (its face, weight, a small sign of the app's own), not typed in the body font. Mark,
  ground and that one thing are on every screen, the quiet ones too.
- The screen's answer is large: a display size at least 2.5 times the body text, set in words a person would say.
  A date or a section name is not the headline.
- The app has a ground or a colour of its own on more than a button: a band, a column, a surface that means
  something. Neutrals alone are for the dense rows, not for the whole app.
- Things are shown as themselves where it helps choose: the owner's own photos, with a slot for each, or one set
  of licensed photos until then. A visitor screen of a business with a room, people or made things has a place for photos
  of them in its first two screens. A slot is one the owner fills without code. No props that only fill a
  scene and no stand-in faces that are one drawing recoloured: until there is a photo, an initial. A drawing
  reads at the smallest size it is used, or it goes: broken or dashed outlines look like a fault.

## The picture

One strong photograph does more than any drawing. Flat icons, toy objects and dull photos are what made screens
look cheap.

- **Order:** the owner's photo. Else a free one: WebFetch `https://unsplash.com/s/photos/<query>` lists
  `images.unsplash.com` files, which `curl` downloads at `w=2400` (Unsplash License), or CC0 from StockSnap. Else,
  when no good photo of the thing exists or the network refuses the hosts, a lit render of the thing itself
  (`pip install bpy`: matte material, one key light, a contact shadow), and say so. Serve the file from the app and
  write file, source URL and licence in `forge-work/design/photos.md`. Never another app's or a rival's pictures,
  never a file without a stated licence.
- **Choose by looking:** put 6 to 12 candidates on one contact sheet and look at it. Take the one that shows the
  very thing the screen is about, sharp, in good light, with a calm side for words. Posed people, museum pieces and
  busy rooms are out. A weak photo is worse than none.
- **Build the screen round it:** the field colour and the one accent come out of the photo, which runs to the edge
  and fades into the field; the words sit on its calm side. No card floating on it, no cut-outs strewn about.
- At 390 a large photo is at least a third of the screen high, or it is left out; a thin strip is neither.
- Rows of items get pictures of one set (same light and ground) or none. The owner can swap each without code.

## Login and work screens

They are designed as fully as the front door, never as what is left over.

- **Login:** one large picture from the app's world, one line in the heading face, a plain form: labels above, show
  password, the error next to its field, a busy state on the button. At 390 the picture is a band and the form
  starts in the first screen.
- **Work screens** (overview, list, detail, users, settings): serious, modern business software. No selling
  headline, no coloured band, no display type, and no drawing or photo that is only there to fill space. A
  thumbnail of a real thing the job is about is content.

The shape that holds, from screens the owner of such a business judged, is the default until the app's own
look or the user says otherwise:

- **Shell.** On a desktop a quiet side menu (the app's mark and name, search, the screens with a count where one
  helps, who is signed in) and a thin top bar: where you are, and at most one primary and one other action. On a
  phone the menu is a bar at the bottom, with the primary action above it.
- **Head.** The page's plain title, beside it a status that says what needs attention, under it one line of
  facts. Figures only when someone acts on them, and then in one quiet strip.
- **The work, in the form the trade itself uses**: a planning board (a row per thing, a bar per booking, today
  marked, moved by dragging), a table with a tick box and a status per row, or a record with its history beside a
  panel of details. Where the job is to move or tick things, it is done on the screen itself, with undo; a new one starts from the
  empty place it will take. No name is cut off, and a message never covers a row.
- **Finish.** White, 1px lines, hardly any shadow, corners 6 to 10px, one interface face, tabular figures. The one
  accent marks the primary action and where you are; amber and red only what needs attention. Dense, and calm.

Empty, error, filtered and done states are built, and the numbers agree between screens.

## Pass or redo, before anyone sees it

Open each screen's 390 by 844 and 1440 by 900 still and answer. One "no" means it is not ready.

1. Can you read the screen's answer and press its one action without scrolling, also at 390?
2. A work screen: is everything on it there for the job? A decorative block, a big-number card nobody acts on or
   the same fact twice is a no.
3. In a drawing of the work, when there is one: is each mark the thing itself, with its name?
4. Are the pictures of repeated items one set, or absent? Does each large photo show what its screen is about,
   not merely decorate a side?
5. Beside the best reference: is there nothing theirs does clearly better? Name it and fix it.

## 1. Think before pixels

- **Each screen answers one question** for one person in one moment. Write it down first ("which booking is
  next?"). Whatever does not help answer it moves down, folds away or goes.
- **Content first, with real data.** Lay the screen out with the app's true values, the longest name, zero
  rows, one row and a thousand. A layout that only works with three tidy cards is not finished.
- **Pick the form from the data.** Compare rows: a table. Scan by time: a timeline or calendar. Act on one
  thing: a detail view. Cards only when items are few, different in kind and looked at one by one. A grid of
  equal cards is what happens when nothing was decided.
- **Show the next step, not every option.** One primary action per screen, filled and the strongest thing there;
  the rest is quieter or one click away. Defaults filled in, choices remembered.
- **The first phone screen** of a working screen (390 by 844) holds the answer, the primary action and, on a list, three rows of it.
  Search and filters come first only when looking something up is the job.
- **Say each thing once.** What is large in one place is not repeated below it: the step at hand is not also a row in
  the list, which shows only what comes next, a line each. One accent colour marks the step at hand, not the route
  and the list as well; ground and picture keep their own colours.

## 2. Hierarchy and space

- Squint at the screenshot: the first thing seen is the answer to the screen's question, the second the main
  action. If two things shout, turn one down.
- At most three text levels in one block. Size, weight and muted colour do the work before boxes and colour.
- Space groups: clearly more between groups (24 to 48px) than inside them (4 to 12px). Steps of 4 or 8 only.
- A border, a background or space: one of the three per group, not all. No card inside a card.
- One left edge per column; numbers right-aligned with tabular figures; labels near their values.

- On a desktop a working screen uses the width: navigation of its own, the picture and the list side by side,
  never a narrow column in the middle.

## 3. Type and colour

- Visitor screens: text 16px or larger (18px for reading). Working screens: 13 to 14px, labels and meta
  12px at least, contrast AA, nothing lost at 200% zoom. Line height 1.4 to 1.6, headings 1.1
  to 1.25. Lines of 45 to 80 characters: a full-width paragraph on a wide screen is a fault.
- A scale with real jumps (for example 14, 16, 20, 28, 40), two weights or three.
- One colour world of the app's own carries it: the name, the picture of the work, the numbers that belong
  together, the primary action. Not grey cards with one bright button. Red, orange and green only mean
  something. Colour never carries a meaning alone.

## 4. Behaviour

- Every list, form and panel has its loading, empty, error and full state designed. The empty state says what
  this is and gives the first action; the error says what happened and what to do, next to where it happened.
- Anything slower than 300ms shows progress without the layout jumping. Saving keeps what was typed.
- Destructive actions can be undone, or ask with the thing's name.
- Forms: a label above each field, the right keyboard and autocomplete, validation when a field is left.
- At 390px every button, link and field a finger uses is at least 44 by 44px, also the small ones in a list row.
- At 390px it is designed again, not shrunk: the main action within thumb reach, no sideways scroll, tables
  become rows that still compare and keep every action the desktop row has.

## 5. The finish

Look at the window itself, not only the full page (`--viewport-only`, at 390 by 844 and 1440 by 900), filled with
the longest real values (a long surname, "donderdag", a four-figure price): no text runs into other text and no
main button is cut by the edge. Then walk every screen once for these: each colour, shape or dot that codes something has its word next to it (filled
means taken, not free); a warning on the list is also on the detail; lists are in the order their words promise;
no separator with nothing after it; nothing meant for the builder on screen (TO-FILL, a note that pictures are
not real): an unknown fact is a setting the owner fills in, or is left off. A light and dark
switch stands on screen only where the app had one or the user asked: else the app follows the device.

## 6. The bar

Lay your screen beside the best reference at 1440, then at 390. Would a stranger pick theirs? Then change the
picture, the type or the space and look again; do not explain it away.

Open the reference stills of `forge-work/design/references.md` next to yours. Ask of each screen: would the
people who made those ship this? Name what theirs does that yours does not (a clearer first thing, calmer
alignment, better empty state, real density) and fix that. Learn the principle; never copy the pixels, colours,
words or art.
