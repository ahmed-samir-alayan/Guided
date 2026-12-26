# Data model and safe migrations

For a change that adds or alters stored data. Facts about PostgreSQL are from its current manual ([ALTER TABLE](https://www.postgresql.org/docs/current/sql-altertable.html), [CREATE INDEX](https://www.postgresql.org/docs/current/sql-createindex.html)). Check the manual of the version and database in use.

## Shape the data

| Question | Default | Choose otherwise when |
| --- | --- | --- |
| One status field or several flags? | One status with a closed set of values. Flags allow impossible mixes, such as approved and cancelled | Two facts are truly independent, such as status and archived |
| Reuse an existing date or person field? | Only when every reader still tells the truth. Otherwise add `cancelled_at` and `cancelled_by` | The meaning is the same |
| How to keep history? | A separate table: record, from, to, who, when, reason. Rows are only added | Nobody will ask what happened. Then two fields are enough |
| Text, number, or table for a list of choices? | Text plus a database check | People edit the choices in the app. Then a table |
| What does empty mean? | One meaning, written down: unknown, not yet, or does not apply | Two meanings need two fields |
| Copy a value or link to it? | Link. Copy what must not change later: price, name on an invoice, address of a sent order | Reading speed was measured |
| IDs | What the project uses. Do not show a guessable number where counting them tells a secret | |
| A rule that must always hold | In the database: unique, foreign key, check. Code alone loses to two requests at once | It spans systems |

One row for "one active thing per person": a partial unique index, such as `UNIQUE (user_id) WHERE ended_at IS NULL`.

## Change stored data without an outage

Old and new code run side by side during a release, and a rollback brings the old code back. So each step must work with both.

| Step | Do | Finish signal |
| --- | --- | --- |
| 1. Expand | Add the new column or table, empty allowed. Old code does not notice | Old version still passes its tests on the new schema |
| 2. Write both | New code writes old and new | A new record has both |
| 3. Backfill | Fill old rows in batches of about 1,000, able to stop and start again, with a count of rows left | Count left is 0. Totals match before and after |
| 4. Read new | Switch reading, behind a flag if the risk is high | Screens and reports show the same numbers |
| 5. Contract | Stop writing the old one. Drop it in a later release | Nothing reads it: code, reports, exports, other teams |

A small app with one server and a short pause may do 1 to 4 in one release. Say so, take a backup first, and still test with old rows.

## Commands that lock a busy table

| Wanted | Risk | Safer |
| --- | --- | --- |
| Add a column with a constant default | None in current PostgreSQL. The table is not rewritten | |
| Add a column with a changing default, such as a random ID | The whole table is rewritten | Add it empty, backfill in batches, then set the default |
| Make a column required | Reads the whole table under a strong lock | Add `CHECK (col IS NOT NULL) NOT VALID`, backfill, then `VALIDATE CONSTRAINT`, which lets reads and writes continue. Recent versions also take `NOT NULL ... NOT VALID` |
| Add a foreign key or check | The same | The same two steps |
| Create an index | Blocks writes until done | `CREATE INDEX CONCURRENTLY`, outside a transaction. If it fails, an `INVALID` index stays: drop it and repeat |
| Rename or change a type | Breaks the running old code | A new column, then the five steps |
| Any of these behind a long query | Everything waits in line | Set `lock_timeout`, such as 5 seconds, and try again |

## Before running it

- Ask first: a new schema or a change to real data needs the user's yes. Work on a copy until then.
- Try it on data with old rows: empty fields, values from years ago, duplicates that break the new unique rule. Find them with a query first.
- Write the way back. If a step cannot be undone, such as a dropped column, say it before running it.
- Keep a migration that has run elsewhere unchanged. Add a new one.
- State the number of rows touched, before and after.
