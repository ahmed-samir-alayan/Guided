# Every element: what to ring, what "done" means, what goes wrong

Load this when a stop is on anything but a button or a plain form. Find the row and read only that one.

"Done" is what `doneWhen` or `watch` checks. **Tested** marks the ones that run in the repository's browser tests with the bundled engine.

## Contents

- [Buttons and choices](#buttons-and-choices)
- [Text and search](#text-and-search)
- [Pickers and files](#pickers-and-files)
- [Lists, tables, boards](#lists-tables-boards)
- [Navigation and panels](#navigation-and-panels)
- [Layers](#layers)
- [Drawing surfaces](#drawing-surfaces)
- [Keyboard and gestures](#keyboard-and-gestures)
- [States and sensitive steps](#states-and-sensitive-steps)

## Buttons and choices

| Element | Ring | Done when | What goes wrong, and phone or keyboard notes |
| --- | --- | --- | --- |
| **Button** (tested) | The button | The thing it opens or makes is on the page | A click is not a result. A disabled button needs its reason in the text |
| **Icon button** | The button, `gap: 4` | As above | No word on screen to quote. Name what it looks like and does: "Press the bell". It needs an `aria-label`. Keep 44 px on phones |
| **Toggle, switch** | Label and switch together | State equals the wanted value: `el.checked`, `aria-checked` | If it is already on, the step must pass, not ask to turn it off. Say what changes in the app |
| **Checkbox group** | The group, not one box | At least one is checked, or the named one | "Any of these" with one box ringed |
| **Radio** | The whole group | The value changed or equals the wanted one | Arrow keys change the value at once. Do not finish on focus |
| **Segmented control, chips** | The row | Selected value | It wraps on phones. Ring the row, never a position |
| **Split button** | The part you mean | As for button or menu | Two targets in one box. Say "the arrow beside Save" |

## Text and search

| Element | Ring | Done when | What goes wrong, and phone or keyboard notes |
| --- | --- | --- | --- |
| **Text field** (tested) | Field and label. `fields` does this | Valid value, not "typing began" | Finishing at the first letter pulls the card away. The phone keyboard hides half the screen: the card gets short by itself |
| **Several fields** (tested) | One step with `fields` and `submit` | The app confirms the save | Never one ring around a tall form. Never clear a draft |
| **Search** | The box | Results are on the page | Wait for results, not for text. Say what to type if sample data is thin. Zero results needs its own words |
| **Combobox, autocomplete** (tested) | The input | A choice was made: stored value, not the text | The list often sits at the end of `<body>`. The engine finds `[role=listbox]` and lights it too. A list that closes on blur must not lose focus to the card |
| **Multi-select, tags** | The whole control with its chips | Number of chosen values | The control grows, so the ring must follow. Say how to remove one |
| **Password** | Field and its rules | The app accepts it | Never show, log, or suggest a value. Point at the rules, not at the text |
| **One-time code** | The group of boxes | The app accepts it | Often several inputs that jump. No step may steal focus. Offer "Send again" in words, and never press it for people |
| **Rich text editor** | The editor, then the toolbar in a second stop | The document holds what was asked, from the editor's own state | Canvas-like DOM. Never write into it. A floating toolbar appears on selection: name it in `avoid` |
| **Code editor** | `region` around the lines | The app's result, such as a passing run | Virtual lines. Tab is a character here, so tell people how to leave |

## Pickers and files

| Element | Ring | Done when | What goes wrong, and phone or keyboard notes |
| --- | --- | --- | --- |
| **Native select** | Label and select | Value changed or valid | The open list is drawn by the system: nothing can point into it |
| **Date picker** (tested) | The field. The open calendar joins the light by itself | The field holds a valid date | A calendar in a portal without a role is not found. Give it in `avoid`. Do not teach the calendar, teach which date |
| **Time picker, wheel** | The field | Valid time | On phones a full sheet opens. Let it cover the card, and go on when it closes |
| **Color picker** | The swatch | Value changed | Eyedropper and canvas eat pointer events. One stop only |
| **Slider** | Track and value label | `change`, not `input` | A stop that finishes during the drag. Say the value to aim for only if it matters. Arrow keys work too |
| **Stepper** | Both buttons and the number | Value at least the wanted one | Fast presses. Count the value, not the clicks |
| **File upload** | The drop area with its button | The upload finished, with the app's id | The system dialog takes focus away. "File chosen" is not "uploaded". Offer a sample file. Name the size limit |
| **Camera, microphone, location** | The button that asks | The app got permission | Say why before the system asks. "Denied" needs its own words, because it asks only once |

## Lists, tables, boards

| Element | Ring | Done when | What goes wrong, and phone or keyboard notes |
| --- | --- | --- | --- |
| **List with a button on each row** | The list when any row will do, else one row | The result on that row | "Press Lend" on an empty list: set `missing`, or add the "make one" step first |
| **Row just made** | The row, by its new id through a function | - | It is sorted or filtered away. Clear the filter in `prepare`, or say where it went |
| **Data table** | A header, a column cell, or the toolbar, not the whole table | Sort or filter state changed | Wider than a phone: the column is off screen. Scroll it first, or teach the phone's card view |
| **Row selection, bulk actions** | The checkbox column, then the bar that appears | Number selected, then the result | The bar appears at the bottom, under the card |
| **Virtual list** (tested) | A function that finds `[data-id="…"]`, with `prepare` that scrolls to it | - | Row nodes are reused. A saved element points at another person's row a second later |
| **Endless list** | The first items | - | "At the bottom" never comes. Do not ring the end |
| **Sortable list** (tested) | The whole list | The order changed, by drag or by button | A tour that listens for `drop` misses the keyboard. Say both ways. There must be one without dragging (WCAG 2.5.7) |
| **Drag and drop between places** (tested) | The item: `item: true` with `subject` | `place !== startPlace` | The card lies on the path. Put it aside with `placement`. Touch often needs a long press: say it |
| **Kanban board** (tested) | The card in hand, wherever it goes: `subject` | The card's column | Columns scroll sideways on phones. Teach the "Move to" menu there |
| **Tree** | One branch with its arrow | `aria-expanded` or the selected node | A closed parent hides the target. Open it in `prepare` |

## Navigation and panels

| Element | Ring | Done when | What goes wrong, and phone or keyboard notes |
| --- | --- | --- | --- |
| **Tabs** | The tab to press | `aria-selected` and the panel is shown | A twin button in a closed panel. Target `[role=tabpanel]:not([hidden]) …` |
| **Accordion, details** | The header | It is open: `open`, `aria-expanded` | Opening pushes everything down. The ring follows by itself |
| **Side navigation** | The item, with its group | The route changed | Folded to icons or behind a menu on phones. Use `when`, or write a second set of steps |
| **Bottom navigation** | The item | The route changed | The card belongs above it. Mind the home bar on iPhone |
| **Breadcrumb, pagination** | The whole bar | - | Too small to teach. Put it in the text of another stop |
| **Split view** | One pane | - | One pane at a time on phones, so two sets of steps |
| **Carousel** | The frame with its arrows | The slide index | Auto-play moves the target. Pause it in `prepare` |
| **Command palette** | The button that opens it, or none | The palette is open | It is a modal: the card moves in. Escape belongs to the palette first |

## Layers

| Element | Ring | Done when | What goes wrong, and phone or keyboard notes |
| --- | --- | --- | --- |
| **Menu** (tested) | Its button first. The open menu joins the light by itself | The menu is open, or the item's result | Some menus close when focus leaves. Then explain the items from the closed button |
| **Context menu** | The item to press on | The menu is open | Nobody guesses a right click or a long press. Offer the visible button if there is one |
| **Dialog** (tested) | The dialog, or a part of it | It closed with the result | The card must live inside. The bundled engine moves itself. It keeps its own Escape |
| **Drawer** (tested) | A part inside | - | It slides, so a ring measured too early is off. The engine measures until it rests |
| **Bottom sheet** | A part inside, with the sheet fully open | - | It can be dragged. Little room is left, so use short text |
| **Popover, tooltip** | The control that shows it | - | Two bubbles at once. Close theirs in `prepare` |
| **Toast** | Never | The event behind the toast | It is gone before anyone looks. Ring the thing that was made |
| **Cookie or consent bar** | Never | - | Wait for the choice before the tour starts. Never choose for people |

## Drawing surfaces

| Element | Ring | Done when | What goes wrong, and phone or keyboard notes |
| --- | --- | --- | --- |
| **Chart** | `region` around one series, or the legend | - | Say what to read, not what a chart is. Ring positions change with data: compute them from the chart's own scale |
| **Map** | `region` around the marker, or the search box | The app's selection | Two fingers to scroll on phones. Markers move with zoom: read the position in the function |
| **Canvas editor** (tested) | `region` from the app's model | The app's state | Nothing for screen readers inside. Point to the list view if there is one |
| **Video player** | The controls row | - | Pause it. A timed tour over a video is unreadable |
| **Iframe, same site** (tested) | `region: (el) => el.contentDocument.querySelector('#x').getBoundingClientRect()` | A message or state from inside | Scrolling inside is not seen. Another site's frame cannot be read: ring the frame |

## Keyboard and gestures

| Element | Ring | Done when | What goes wrong, and phone or keyboard notes |
| --- | --- | --- | --- |
| **Shortcut** | The button that does the same | The result, by either way | Teach it after the button. Show ⌘ or Ctrl by platform. Hide it on touch with `when` |
| **Swipe on a row** | The row | The action's result | Nothing shows that it exists. There must be a visible way as well |
| **Pinch, zoom** | The surface | The scale changed | The engine follows pinch zoom. Also show the plus button |
| **Pull to refresh** | None | - | People know it. No stop |

## States and sensitive steps

| Element | Ring | Done when | What goes wrong, and phone or keyboard notes |
| --- | --- | --- | --- |
| **Empty** | The "make one" button | The first item exists | Text about rows that are not there. See [patterns.md](patterns.md#empty-state) |
| **Loading, skeleton** | Wait | - | A ring on a skeleton. Target something that exists only after loading |
| **Error** | The failed part with its retry | The retry worked | The guide goes on as if nothing happened |
| **No permission** | None | - | `when: () => can('publish')`. Ask the app's own check |
| **Confirm a delete, send, publish** | The first button, never the last one | Stop before the last confirm | Real harm on real data. Say what the last button will do, and end there |
| **Autosave** | The "Saved" mark | The app says saved | There is no button to press. Say so |
| **Undo** | The undo control, right after the action | - | It disappears. Mention it in the text of the action |
