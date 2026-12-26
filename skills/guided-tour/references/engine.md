# Use the bundled engine

Load this when you copy the engine modules, or connect practice to a save.

## Install

| The app | Copy from `assets/` | Import |
| --- | --- | --- |
| A few plain files, no build step | `guided-tour.one.js` (50 KB, 18 KB compressed, styles inside) | `<script src="guided-tour.one.js"></script>`, then `GuidedTour.createTour` and `GuidedTour.watchOperation` |
| A bundler or ES modules | `guided-tour.js`, the four `guided-tour-*.js` modules, `guided-tour.css`, `guided-tour.d.ts` in one folder | `import { createTour, watchOperation } from './guided-tour/guided-tour.js'` |

Do not link to the skill folder. **Read `guided-tour.d.ts` for the API**, not the JS files. No dependencies. Tested in current Chrome only. Without the Popover API it falls back to a high `z-index`.

## Make it look like the app

1. Paste the survey's `CARD CSS` line into the app's styles, and correct it by eye.
2. More variables: `--gt-muted --gt-line --gt-ring --gt-good --gt-danger --gt-radius --gt-button-radius --gt-shadow --gt-scrim --gt-width --gt-size`. Give `--gt-ring` a color with 3:1 against the page.
3. Or pass the app's button classes in `classes: { primary, secondary }`. A given class replaces the bundled style in every state but "blocked".
4. Translate every label for each language: `next back done exit skip retry waiting busy missing failed notReady another gone progress`. `assets/button-words.json` has them in six languages.

With nothing set, the card has its own finished look, and follows a dark page.

## Where the help sits

`layout: 'auto'` puts a strip in the page, straight before the block that holds the target, for a task, on screens under 600 px, inside a drawer or dialog, and on a busy page. It covers and dims nothing, moves into the drawer when the task does, and stays out of boxes that the app redraws. A look around on a wide screen gets a floating card. Force one with `layout: 'inline'` or `'floating'`, for the tour or for one step. Name a fixed place with `slot: '#guide'`.

## Items that move

```js
subject: { items: '[data-card]', id: (el) => el.dataset.card, place: (el) => el.closest('[data-lane]')?.dataset.lane,
           reveal: (id) => openTabOf(id), gone: () => t.taken },
steps: [
  { id: 'move', item: true, doneWhen: ({ place, startPlace }) => place !== startPlace,
    ways: [{ for: 'mouse', body: () => t.drag }, { item: '.move', body: () => t.pressMove, also: () => t.noMouse }] },
  { id: 'open', item: '.open', title: ({ subject }) => t.now(nameOf(subject)), after: 'move', doneWhen: isDrawerOpen },
]
```

- `item: true` marks the item, `item: '.open'` a part of it. Before anyone acts it is the first visible one, only as a suggestion.
- The item that the person drags, presses, or opens becomes the subject, and stays it. A move by somebody else does not count.
- Undo in the app makes `doneWhen` false, and the step that has `after` leads back. With `watch`, call `undo()`.
- When the subject is gone, the card says so and offers **Choose another**.
- Words, targets, and `doneWhen` get `{ subject, item, place, startPlace }`.

## Step fields that solve real problems

| Field | Use it when |
| --- | --- |
| `doneWhen: () => boolean` | The result shows on the page: a form is open, a tab is selected |
| `watch` | The result is the app's word: a save, an upload |
| `fields` + `submit` | The step is a form. The ring follows the field in use, then points at the button |
| `after` + `otherwise` | The words are true only when an earlier practice finished |
| `missing` | The target may be absent for a reason worth telling, such as an empty list |
| `item`, `ways` | The step is about an item, or can be done in more than one way |
| `prepare` | The step needs a panel or a scrolled list first |
| `region: (el) => ({ x, y, width, height })` | The target is part of a canvas, chart, map, or same-origin iframe |
| `ready` + `readyText` | Next must wait, and the reason can be said |
| `optional`, `when` | The part exists for some people only |
| `fit: 'text'`, `gap` | Borderless text, or tight neighbors |
| `avoid` | Something else must stay visible. Menus, lists, calendars, the field in use, the same form, and controls the text names are found already |

## Connect practice to the app

| The app has | Do |
| --- | --- |
| Events or a store that knows each request | `watchOperation(source, { start, success, failure })` with an id in `event.detail.id` |
| A promise-returning save | Wrap the call: send start, then success or failure, with one new id per call |
| Nothing | Add one small event where the app handles success |

```js
const events = new EventTarget(); let calls = 0;
async function saveReport(data) {
  const id = ++calls;
  const tell = (type) => events.dispatchEvent(new CustomEvent(type, { detail: { id } }));
  tell('start');
  try { const row = await api.save(data); showRow(row); tell('saved'); }   // after the screen is updated
  catch (error) { showError(error); tell('failed'); }
}
```

`busyText` and `failText` replace the default status words. `watch` receives `{ signal, busy, fail, done }` and starts when the tour opens, so listen to the app, not to the step's button. Pass `signal` to every listener. After exit, calls from the old tour do nothing.

A save that finishes at once (plain local state) needs no `watch`: `doneWhen: () => items.length > before`, with `before` read when the tour starts.

## React, Vue, and others

Create the tour once per mounted screen, and close it on unmount. Refs and selectors both survive rerenders.

```jsx
const live = useRef(); live.current = { t, openForm };   // steps read live.current inside functions
useEffect(() => {
  const tour = createTour(tourOptions(live));
  tourRef.current = tour;
  return () => tour.exit('context');
}, []);
```

For a client-side route change, set `activeWhile: () => location.pathname === '/reports'`. Load the module only in the browser, not during server rendering.

## What it decides for you

- A press on the help never reaches the app: not its click-outside handler, not its focus trap. This holds for listeners on `document` in any phase, and on `window` when the engine loads first.
- It shows a step only when the target stands still, and keeps its place while the app redraws.
- The dim and ring never take a click. The card stays off the target, open popups, and the focused field, and gets shorter when a phone keyboard opens.
- Focus goes to the card at the start, then stays where the person works. Tab goes card, target, then on through the page. Shift+Tab returns.
- At exit, focus returns to the launcher, unless the person is using a control in the app. After "menu open, Escape, Escape" it stays on the menu button. Say so in the report.
- Acting early moves the tour on. Cancel leads back to the step that opens the form. A form that closes while its save is running is not taken for a cancel.
- After a skipped practice, stops whose target never comes are passed over. Without a skip, a target gets 4 seconds, then the card offers Try again and Exit guide.
- Progress counts the cards people see. One card alone shows no count.

Limits: no targets inside a closed shadow root or a frame from another site, and no pages that load a new document mid-tour. Start the second page's tour with `start({ at })`.
