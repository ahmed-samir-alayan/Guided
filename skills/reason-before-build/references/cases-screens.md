# Edge cases: screens people use

Print only the kinds you need: `python3 <this-skill>/scripts/cases.py list form`. Each row is a case that breaks real apps, what should happen, and how to see it. Skip a row that cannot happen here. When the project has its own rule, that rule wins.

Kinds in this file: [list](#list-lists-tables-pages) · [search](#search-search-and-filters) · [form](#form-forms-and-editing) · [upload](#upload-file-upload) · [bulk](#bulk-one-action-on-many-rows) · [settings](#settings-settings-and-preferences) · [language](#language-languages-and-direction) · [realtime](#realtime-live-updates) · [offline](#offline-offline-and-sync)

## list: lists, tables, pages

Settle first: the default order and its last tie-breaker, the page size, and what the empty list says.

| Case | Expected | Prove it |
| --- | --- | --- |
| The row that needs the new action is number 21 of a list that shows 20 | It can be reached: pages, "show more", or a search that covers all rows | `probe.py` pages with `has`, then click to it |
| Rows with the same date | A unique last sort key, so no row repeats or vanishes between pages | `probe.py` pages |
| Acting on the last row of the last page | Show the page before it, not an empty page | Do it |
| The count beside the title or on a badge | Counts all matching rows, not the loaded ones | 25 rows, page of 20 |
| Return from a detail page | Same page, filter, sort, and place | Open row 15 of page 2, go back |
| Empty for three reasons: nothing yet, nothing matches, may not see | Three different texts, each with the next action | All three |
| Loading, and failing to load | The old rows or a placeholder of the same size. The error offers a retry and is not the empty text | Stop the server, reload |
| 6 columns on a 360 px phone | Fewer columns, stacked rows, or a box that scrolls by itself. The page does not scroll sideways | `walk.py` check at 360 |
| Long names, no spaces, 0 and 1 results | Wraps, no overlap, right plural | A 60-letter name |

## search: search and filters

Settle first: which fields are searched, and whether filters join with "and".

| Case | Expected | Prove it |
| --- | --- | --- |
| Search, then page 3, then a new word | Back to page 1 | Do it |
| Search covers only loaded rows | Searches all rows on the server, or says it does not | Look for row 21 |
| Arabic alef with and without hamza, É and e, Arabic and Latin digits, upper and lower case | One written rule for letter forms, accents, case, and digits | One of each |
| Quote, percent, underscore, brackets | Plain characters, no error, not a wildcard | `probe.py` inputs with "50%" |
| Fast typing | Waits about 250 ms. A slow old answer never replaces a newer one | Delay the first answer |
| Link shared, or page reloaded | The filter is in the address | Reload |
| Filter value that no longer exists | Ignored with a visible note | Edit the address |
| Active filters hidden on a phone | The screen shows that a filter is on, and clears it in one tap | 360 px |
| Results the person may not open | Not shown, not counted, not suggested | `probe.py` access |

## form: forms and editing

Settle first: required fields, who may edit after sending, and what happens to a half-finished form.

| Case | Expected | Prove it |
| --- | --- | --- |
| Double click on Send, or a retry after a timeout | One record. Disable the button, and also refuse the copy on the server | `probe.py` race |
| The server refuses one field | The message sits beside that field, focus goes to it, and all other input stays | Send bad data past the browser checks |
| Someone else saved first | The second save is refused with the newer version shown. No silent overwrite | Two windows in `walk.py` |
| The session ends while typing | Sign in and find the text again | Delete the cookie, press Send |
| Leaving with changes | A warning, or a kept draft | Type, press back |
| Spaces only, 5,000 letters, emoji, markup | Trimmed, limited with a counter, stored whole, shown as text | `probe.py` inputs |
| Field shown only for some answers | Its old value is not sent or saved once hidden | Fill it, switch the answer, send |
| Keyboard, screen reader, phone keyboard | Labels, Enter sends, errors are announced, number and email keyboards | Tab through it |
| After success | Says what happened and what comes next, and Back does not send it again | Press Back, then reload |

## upload: file upload

Settle first: types, size, count, who can open the file later, and how long it is kept.

| Case | Expected | Prove it |
| --- | --- | --- |
| A page or script renamed to .jpg | The server checks the content, not the name or the browser's type | Upload one |
| Name such as `../../a.php`, 300 letters, or Arabic | The stored name is made by the server. The original is kept as text for display | All three |
| Too large, zero bytes, or over the count | Refused before the wait, with the limit in the message, and again on the server | One of each |
| A phone photo | Right way up, location data removed, HEIC handled or refused clearly | A real photo |
| Connection lost at 80% | Retry works. No half file and no orphan record | Cut it |
| The link of a private file | Checked per request or expires. Another team's file is refused | `probe.py` access |
| Opening it in the browser | Sent as a download, or from another domain. An SVG or HTML file never runs on the app's domain | Upload an SVG with a script |
| Replace or delete | The old file goes too, or stays in the history on purpose | Look in the storage |
| Same picker twice with the same file | Works the second time | Do it |

## bulk: one action on many rows

Settle first: does "all" mean this page or the whole filter, and what happens to rows that do not qualify.

| Case | Expected | Prove it |
| --- | --- | --- |
| 10 chosen, 3 do not qualify | Say so before the action. Afterwards: 7 done, 3 not, with names and reasons | Mix statuses |
| "Select all" with 5 pages | The text says "all 94" or "20 on this page", and does that | Count afterwards |
| Selection, then a filter or page change | Hidden rows are not acted on silently | Select, filter, act |
| It fails in the middle | Done rows stay done, the rest can be tried again, nothing is done twice | Stop it at row 5 |
| Rights differ per row | Checked for each row on the server | Add another team's ID to the call |
| 5,000 rows | Runs in the background with progress. Limits on the size of one call | Try it |
| Emails per row | One summary, not 5,000 messages | Count the outbox |
| Undo | Restores exactly those rows | Undo, compare |

## settings: settings and preferences

Settle first: is it per person, team, or everyone, who may change it, and what the default is.

| Case | Expected | Prove it |
| --- | --- | --- |
| Nobody has set it | The app behaves as before the change | An old account |
| Person, team, and global values disagree | One written order, and the screen shows where the value comes from | Set all three |
| Changing it while others work | Takes effect at a known moment. Work in progress is safe | Two windows |
| Does it change the past | Old records keep what was true then | Change, open an old record |
| A saved value that is no longer offered | Falls back to the default and does not crash | Plant one with `walk.py` storage |
| Older browser storage | Read, converted once, and never wins over the new rule by accident | Plant the old shape |
| A risky setting | Says the effect, asks once, and is written to the history | Read the screen |
| Many settings | Do not add one when a good default would do | Ask why it exists |

## language: languages and direction

Settle first: which languages the screen supports today. New text ships in all of them.

| Case | Expected | Prove it |
| --- | --- | --- |
| New button, label, error, empty text, email, export header | In every supported language, in the project's wording | `finish.py check` |
| "1 items" | Plural rules of the language. Arabic has six forms: 0, 1, 2, 3 to 10, 11 to 99, and the rest | Counts 0, 1, 2, 3, 11, 100 |
| Sentences built from parts | One text with named holes, because word order differs | Read the Arabic |
| Text 40% longer | Buttons and tabs grow or wrap | German, or doubled letters |
| Right to left | Layout, arrows, and progress turn. Numbers, phone numbers, code, and logos do not | `walk.py` check, then look |
| An Arabic sentence with "ABC-12 (3)" inside | Reads in the right order: `<bdi>` or `dir="auto"` around values | A Latin ID inside Arabic |
| Dates, digits, and money | The platform's formatter with the user's locale, not string cuts | Two languages |
| Errors from the server | A code that the screen translates, not an English sentence | Cause one in Arabic |
| Missing text | Falls back to the main language and is reported. Never shows `claim.status.cancelled` | `walk.py` check |

## realtime: live updates

Settle first: how fresh it must be. Refreshing every 30 seconds is often enough.

| Case | Expected | Prove it |
| --- | --- | --- |
| The connection drops for 2 minutes | Reconnects with growing waits, then fetches what it missed | Stop and start the server |
| The same event twice, or out of order | Applied once, newest version wins | Send version 3, then 2 |
| A row changes while the person edits or points at it | It does not jump or lose text. Offer "2 new" | Two windows |
| Rights are taken away | The stream stops for that person | Remove the role while connected |
| The tab sleeps | Fresh on return | Hide it, change data, return |
| Several server copies | Events reach people on the other copy too | Two processes |
| 500 events in a second | Grouped on screen. The page stays usable | Send a burst |

## offline: offline and sync

Settle first: what may be done offline, and who wins a conflict.

| Case | Expected | Prove it |
| --- | --- | --- |
| Save offline, close the app, open it again | The change is still there and marked as not sent | Do it |
| Send again after a lost answer | One record: the device gives each change an ID | Drop the first answer |
| Edited on two devices | A written rule per field. Never silent loss | Two devices, both offline |
| Refused later by the server | The person sees which change, why, and what to do | Remove their right while offline |
| Order of changes | Create goes before edit. One failure does not block all others | Queue three |
| Wrong clock on the device | The server's time decides the order | Set the clock back a day |
| App updated with old changes waiting | They are still understood | Queue, update, sync |
| Sign out, or another person signs in | Private data is removed. Unsent work is warned about | Switch users |
