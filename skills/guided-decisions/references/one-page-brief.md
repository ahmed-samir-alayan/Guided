# One-page brief

Read this when the user wants something to show, print, or send to a person who decides. For a plain answer, stay in the chat.

`scripts/brief.py` makes one HTML page from the comparison file: the call, the reasons, the options side by side, a small chart of where the answer changes, the first step, and the open approvals. It works in English and Arabic, on a phone, in dark mode, and prints on one A4 page. It needs no network and no other files.

## Steps

1. Start from `python3 scripts/brief.py --example` or `--example ar`. The comparison part is the same file as for `compare.py`. Settle the sums first.
2. Add `labels`, so that the reader sees words and not field names: `"year_cost": "Cost for the year"`. Label options, inputs, measures, units, and sources in the reader's language.
3. Write `brief`:

   | Field | Write | At most |
   | --- | --- | --- |
   | `lang` | `en` or `ar`, the reader's language | |
   | `title`, `for`, `by`, `date` | The question, and who it is for and from | 80, 40, 40, 30 characters |
   | `call` | The call with its condition, as one sentence | 140 |
   | `confidence` | High, medium, or low, and the reason | 130 |
   | `why` | Up to 3 reasons, each with its number | 110 each |
   | `cost` | What it costs or risks, with a number | 160 |
   | `changes` | Up to 3 facts that would change the call | 110 each |
   | `first` | Who does what, by when | 150 |
   | `approvals` | Optional: `who`, `what`, `status` (`open` or `given`). Filled from `approval` in the file when left out | 3 rows, 50 each |

4. Run `python3 scripts/brief.py choice.json --out <where the user wants it>/brief.html`. Exit 1 lists numbers that are not in the sums, and a missing approver. Fix the words, not the check. A number that comes from the user and not from a sum can stay.
5. Open the page once and look at it, on screen and in print preview. Say so if you could not.

Keep the comparison file outside the project, unless the user wants it. If the reader is outside the organisation, the page shows your options, limits, and prices: ask before you make it for them.

## What it can draw

| Kind | Chart |
| --- | --- |
| `compare` | Lines over the number that turns the answer, with the expected value and the range. Bars when nothing turns it |
| `test` | Lines over the chance, with the turning point |
| `stages` | One bar for each path, from today |
| `rank` | The capacity, cut into the chosen items |

`sum`, `forecast`, and `rate` give a page without a chart.
