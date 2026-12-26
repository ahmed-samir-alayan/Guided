# Data consistency and sample data

## Set the contract first

- Reuse the project's own definitions and fixtures. Name the source, unit, period, filters, and access scope of every measure before choosing a chart.
- Give a shared measure one definition in every view. For a rate, divide the total by the total. Average rates only when the documented measure says so.
- Compute summaries, charts, and table totals from the same rows. A typed-in total will drift.
- Do not add overlapping groups. Overdue tickets are part of open tickets, not a third group beside open and closed.
- Keep zero, unknown, and out of scope apart, on screen and in the data.
- Do not invent a score or measure to fill a space.

## Make sample data believable

- Write one small fixed scenario from this app's domain, with plausible sizes, dates, and links. Avoid random values on each render.
- Reuse the same IDs and facts in every connected view. If a school has 24 classes of 34 students, every screen says 816.
- Add only the states the demo promises: usually a blank start, one item ready for action, and one with something missing.
- Label the screen as a demo with sample data. Keep fixtures away from real accounts, and never write them to a live service.

## Check it

Run the checker on the JSON fixtures. Without rules, it finds repeated IDs, broken links, and one record with two different values. A small rules file adds counts, sums, rates, and subsets:

```bash
python3 <this-skill>/scripts/reconcile.py src/mock --rules <scratch>/rules.json
```

`--help` shows the rule format, and how to pipe in data that lives in a code module. Keep the rules file out of the project unless the user wants it as a lasting check. For a few numbers, compute them by hand.

The checker reads data, not screens. Compare the rendered numbers with it once: a `walk.py` step such as `{"see": "83%"}` does it.

## When older saved state exists

1. Save a copy in the older shape: the old default, an old total, and fields the user typed.
2. Load it with the new code. `walk.py` plants it with `"storage": {"the.key": "the old text"}`. Note which value wins.
3. Repair only the stale part. Keep typed fields, stable IDs, and valid history.
4. Check a fresh start as well.

Say which kind of data the result used: sample, live, or unavailable.
