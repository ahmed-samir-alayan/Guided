# Edge cases: records, numbers, dates, files

Print only the kinds you need: `python3 <this-skill>/scripts/cases.py status money`. Each row is a case that breaks real apps, what should happen, and how to see it. Skip a row that cannot happen here. When the project has its own rule, that rule wins.

Kinds in this file: [status](#status-a-new-status-type-or-other-value) · [money](#money-amounts-and-quantities) · [datetime](#datetime-dates-times-and-zones) · [delete](#delete-delete-archive-undo) · [import](#import-import-from-a-file) · [export](#export-export-print-download) · [report](#report-totals-rates-and-reports)

## status: a new status, type, or other value

Settle first: from which statuses it can be reached and by whom, whether it is final, whether it can be undone, and whether it needs its own date, person, and reason.

| Case | Expected | Prove it |
| --- | --- | --- |
| A count that subtracts: "waiting = all minus approved" | The new value is counted where it belongs, once | `impact.py`, then add up all groups and compare with the total |
| A negative test: `status !== 'pending'` | Decide each one. It already includes the new value | `impact.py`, group "negative test" |
| Code that reads a date and not the status: `!decidedAt` | A new value gets its own date field when the meaning differs. Never store a cancel as a decision | `impact.py`, group "reads a field written with it" |
| An else branch or default that shows the old label | The new value has its own label and color, in every language | Open each screen that shows one such record |
| A database check, enum, API schema, or form validation refuses it | All of them accept it, and the migration runs before the code | Save one through the real path |
| A jump that is not allowed, such as rejected to cancelled | The server refuses, and says the current status | Call the API directly from each status |
| Two people change the same record together | One succeeds. The other learns what happened and sees the fresh record | `probe.py` race |
| Exports, reminders, scheduled jobs, webhooks, and emails | Each one includes or leaves out the new value on purpose | Run the job once with such a record |
| Existing records from before the change | They keep their meaning. Say what an empty new field means | Load an old record |

## money: amounts and quantities

Settle first: currency per record or per app, tax included or added, where rounding happens, and whether zero and negative are allowed.

| Case | Expected | Prove it |
| --- | --- | --- |
| 0.1 + 0.2 | Store the smallest unit as a whole number, or an exact decimal type. Never a float | Add 0.1 ten times and compare with 1 |
| Splitting 100 three ways | 33.34, 33.33, 33.33. The parts add up to the whole | Sum the parts |
| Rounding each line or only the total | One rule, the same on screen, in the export, and on paper | A list of lines ending in half a unit |
| Currencies with 0 or 3 decimals, such as JPY and KWD | Decimals come from the currency, not from a fixed 2 | Show 1.234 KWD and 1 JPY |
| Two currencies in one list | Never add them. Group, or convert with a stored rate and its date | A mixed list |
| Price changes after an order | The order keeps the price it was made with | Change the price, open the old order |
| Typed as "1,250.50", "1.250,50", or in Arabic digits | Accept what the screen's language uses, or refuse with a clear message. Never read 1,250 as 1.25 | `probe.py` inputs |
| Stock or balance reaches zero with two buyers | The decrease is conditional in one statement, and the second buyer is told | `probe.py` race |
| Partial amounts: part paid, part returned | Totals show ordered, returned, and net apart | One record with two partial returns |

## datetime: dates, times, and zones

Settle first: is it a calendar day (birthday, due date) or a moment (sent at)? Whose zone decides "today"?

| Case | Expected | Prove it |
| --- | --- | --- |
| A calendar day saved as a moment | Store a plain date. `new Date('2026-03-01')` is midnight UTC, so it shows February 28 west of it | Run with `TZ=America/New_York` and `TZ=Asia/Tokyo` |
| "Today" and "overdue" near midnight | Computed in the user's or the branch's zone, not the server's | Fix the clock at 23:30 and 00:30 local |
| A range "from 1 to 31 March" | The last day is included: `>= start and < next day` | A record at 23:59:59 on the last day |
| Clock changes: a day of 23 or 25 hours | Add calendar days, not 24 hours. Future events store local time and zone name | A daily event across the change, in a zone that has one |
| January 31 plus one month | One written rule, usually the last day of the month, kept for the next months | Jan 31, then Feb, then Mar |
| End before start, same day, or years away | Refuse the first, define the second, and warn on the third | `probe.py` inputs |
| Durations and business days | Weekend days are a setting. Friday and Saturday, or Saturday and Sunday | A span over a weekend |
| Formats and calendars | Show in the reader's language, exchange as ISO 8601. 03/04 is two different days | Arabic, US English, and British English |
| Tests that pass only today | The clock is passed in | Run the tests with another date |

## delete: delete, archive, undo

Settle first: hide or erase, who can restore and for how long, and what happens to records that point to it. A legal duty to erase or to keep wins over convenience.

| Case | Expected | Prove it |
| --- | --- | --- |
| Other records point to it | Refuse with a list of what uses it, or keep the name in the history. No blank names, no crash | Delete a used item, then open what used it |
| A soft-deleted row still appears | Every reader leaves it out: lists, counts, search, exports, pickers, jobs, public links | `impact.py --siblings active,archived`, or search each query for the filter |
| A new record with the same unique name | Allowed: the unique rule covers live rows only | Delete, then create the same name |
| Undo after someone else changed things | Restores that item only, and says when it cannot | Delete, edit a neighbour, undo |
| Deleting twice, or in two tabs | The second one is calm: already gone | `probe.py` race |
| Deleting the last admin, the current user, or a default | Refused with the reason | Try each |
| Files, search entries, caches, and copies | Removed or hidden as well | Open the old file link |
| The confirmation | Names the item and the effect. Undo is better than "Are you sure?" for small things | Read it aloud |

## import: import from a file

Settle first: update or add when the row exists, which column identifies a row, and all-or-nothing or row by row.

| Case | Expected | Prove it |
| --- | --- | --- |
| The same file twice | The second run changes nothing | Count before and after |
| 3 bad rows in 500 | A report with row number, column, value, and reason. The rule for the 497 is stated before the run | A file with planted errors |
| Encodings: UTF-8 with a mark at the start, Windows-1256, UTF-16 | Read correctly or refused. Never saved as "Ø§Ù„" | One file of each |
| Commas, quotes, and line breaks inside cells, semicolon files | A real CSV parser, never `split(',')` | A cell with all three |
| Excel damage: leading zeros lost, long numbers as 1.23E+11, dates as numbers | IDs and phones are text. Name the damaged rows | Save from Excel and import |
| Arabic digits, spaces at the end, and letter forms such as alef with and without hamza | Trimmed and compared by one rule, original kept | 123 in both kinds of digits, one with a space |
| 100,000 rows | Streams or runs in the background with progress. No timeout, no half state after a crash | Kill it in the middle, run it again |
| Rows the user may not touch | The same access and validation as the form | Import into another team |
| Empty cell for an existing value | Clear it or keep it: one stated rule | One of each |

## export: export, print, download

Settle first: does it export the page, the filter, or everything, and which columns each role may see.

| Case | Expected | Prove it |
| --- | --- | --- |
| Filter on, 3 pages of results | All rows of the filter, in the shown order, not the first page | Compare the row count with the total on screen |
| A role that sees fewer rows or columns | The export obeys the same rule as the screen | `probe.py` access with `hide` |
| A cell that starts with = + - @, a tab, or a line start | It cannot run as a formula in Excel. No fix is perfect, so quote the field and prefix the cell. Leave real negative numbers alone | Export a name such as `=1+1` |
| Arabic text opened in Excel | Correct letters: UTF-8 with a byte order mark, or xlsx | Open it, or read the first 3 bytes: EF BB BF |
| Commas, quotes, and line breaks in a cell | Quoted, with inner quotes doubled | Read it back with a CSV parser |
| Numbers, dates, and codes | Numbers stay numbers, dates are ISO, codes keep their zeros | Read it back |
| New status, column, or language | Present here too | `impact.py` |
| Nothing to export, or 100,000 rows | A header row and a message, or a file made in the background | Both |
| A shared or guessable link | Needs sign-in or expires | Open it as a visitor |

## report: totals, rates, and reports

Settle first: write the definition in one sentence: what is counted, over what, in which period, by which date, for whom.

| Case | Expected | Prove it |
| --- | --- | --- |
| A rate over groups | Total over total, never the average of the rates | `reconcile.py` ratio |
| Nothing eligible | "No data", not 0% and not NaN | An empty period |
| Which date decides the period | Created, decided, or paid: one, and named on screen | A record created in March and closed in April |
| Click a number to see its rows | The list holds exactly that many rows | Compare for each number |
| The same measure on two screens | One function or query feeds both | Compare the two for the same filter |
| Parts of a total | Shares add up to 100 after rounding, or say why not | Three equal parts |
| Records that change later | Decide: the report shows the past as it was, or as it is now | Edit an old record, run it again |
| Joins that multiply rows | Count distinct records | A claim with two attachments |
| Comparison with the last period | Same length, same definition. From zero, show "new", not infinity | A first month |
| A person who may see only part | The total covers only what they may see, and says so | Two roles, one report |
