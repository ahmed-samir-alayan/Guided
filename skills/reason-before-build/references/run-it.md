# Speed, running it, and going back

## Speed

Measure with realistic size before you tune: 10,000 rows, not 10. Write the number before and after.

| Sign | Usual cause | Fix |
| --- | --- | --- |
| 1 query for the list and 1 more per row | Data loaded inside a loop | Load all at once: a join, `IN (...)`, or the ORM's eager loading. Count the queries in a test |
| Slow with a filter or sort | No index that fits | An index on the filter columns first, then the sort column. Check with `EXPLAIN` |
| Memory grows with the table | Everything is loaded to count or filter it | Count and filter in the database, read in pages |
| Late pages are slow | A large offset | Continue after the last key seen |
| Slow first view of a page | Large script, large pictures, one request waiting for another | Split, size the pictures, ask in parallel |
| Slow only for one customer | Their size | Test with their size |
| It got slow after this change | Compare the two versions with the same data | |

Targets for web pages, at the 75th percentile ([web.dev](https://web.dev/articles/vitals)): largest content within 2.5 s, answer to a tap within 200 ms, layout shift 0.1 or less. For an API used by a screen, agree on a number. Under 300 ms for a normal list feels quick.

A cache needs four answers first: what is the key (with the person and the customer), when is it wrong, who clears it, and what happens when it is empty. Without them, do not add one.

## Know that it works

| Need | Least that is useful |
| --- | --- |
| Logs | One line per failed action: what, which record, which user ID, request ID. No secrets, no bodies |
| Errors | They reach a person, grouped. An error that is caught is logged or shown, never dropped |
| Health | An address that checks the database too |
| Jobs | Time of the last success, and an alarm when it is too old |
| The change itself | One number that shows it is used, and one that shows it hurts |

## Go back

| Change | Way back |
| --- | --- |
| Code only | The last version. Know the command and how long it takes |
| Code and schema | Works only when the old code runs on the new schema. See the five steps in [data model](data-model.md) |
| Data | A backup that was restored once as a test, or an "undo" script |
| Risky behavior | A flag with an owner and a date to remove it. Off must work as well as on |
| An outside effect: mail sent, money moved | None. Start with 1 record, then 10, then all |

## Settings and secrets

- All settings come from the environment, are checked when the app starts, and have an example file without real values.
- A missing one stops the start with its name. It does not fail on the first request at night.
- A secret that was committed is burned: replace it, do not only delete the line. Tell the user, and do not print it.
