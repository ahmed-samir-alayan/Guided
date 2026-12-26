# Screens: states, phones, direction, accessibility

For a new screen or a control on an existing one. Follow the project's components first. The project's own look wins over any taste here.

## Every state has a drawing

| State | Show | Usual fault |
| --- | --- | --- |
| Loading | The shape of the result, after about 300 ms. Older data stays while it refreshes | A jump when the data arrives |
| Empty, first time | What this is for, and the button that starts it | "No data" |
| Empty, filtered | "Nothing matches", and a way to clear the filter | The same text as above |
| Error | What failed in plain words, what is safe, and Try again. The input stays | The empty text, or a raw code |
| Partly loaded | What is there, and what is missing | All or nothing |
| No right | Why, and who can help, if that is not a secret | A blank page |
| Saving | The button shows it and cannot be pressed twice | Two records |
| Done | What happened, and the next step. Undo when it is cheap | A toast that vanishes before it is read |
| Changed by others | "Sara cancelled this at 10:20", with the fresh record | "Error 409" |
| Read only, archived, expired | The reason beside the disabled control | A grey button without a word |

One place owns each kind of message: beside the field for a field, at the top for the page, a short notice for a finished action.

## Small and wide

- Check at 360 and 1280 pixels with `walk.py`, or load [page-check.js](../assets/page-check.js) in any browser tool. At 320 pixels, reading must not need sideways scrolling.
- A table on a phone: keep the 2 or 3 columns that decide, stack each row, or let the table alone scroll inside its box, with a visible hint. Then look at the picture.
- Put the main action where the thumb and the eye are. It must not sit below a long list.
- Touch targets: 44 pixels is comfortable. 24 is the least that WCAG 2.2 AA accepts.
- Test with a 60-letter name, a 12-digit number, 0 rows, 1 row, and 200 rows.

## Right to left

- `lang` and `dir` on the page. Use logical CSS: `margin-inline-start`, `text-align: start`, `inset-inline-end`.
- Arrows, steps, and progress turn. Clocks, media controls, checkmarks, charts over time as the project decides, and logos do not.
- Wrap names, IDs, and numbers from data in `<bdi>`. Phone numbers and codes stay left to right.
- New text in the wording of that language, not a word-for-word copy.

## Usable by everyone

Numbers from [WCAG 2.2](https://www.w3.org/TR/WCAG22/) AA:

| Check | Pass |
| --- | --- |
| Text contrast | 4.5 to 1. Large text, 24 px or 18.66 px bold: 3 to 1 |
| Edges of fields, icons, and focus rings | 3 to 1 |
| Keyboard | Every action works with Tab, Enter, Space, and Escape. Focus is visible and not covered |
| Dialog | Focus goes in, stays in, and returns to where it was |
| Names | Every field has a label. Icon buttons have a name. A row's button says which row: "Cancel claim C-12" |
| Change without a reload | `role="status"` for results, `role="alert"` for errors |
| Color | Never the only sign. Add a word or a shape |
| Motion | Respects `prefers-reduced-motion` |

## Shared parts

- Before you edit a shared style or component, find who uses it. Change it for one page only through a new variant or a class on that page.
- One page uses 2 or 3 text sizes and one main button.
- Then look at the picture and ask: what would a busy person do first? If that is not clear, fix the order, not the colors.
