# Changelog

## 3.0.0 (2026-12-26)

- The browser walk closes its isolated browser and removes the temporary profile when cancelled, including during startup.

Version 2.0.0 was a working version and was never published. People who use 1.1.0 get both steps at once.

### New

- **Modes:** `ask`, `plan`, `demo`, `build`, `start`, `fix`, `prove`, and `ship`. Say the word or describe the wish.
- **`work.py`** opens the work with a worksheet of questions about your own app, and closes it only when each one is answered with proof.
- **`impact.py`** lists everything that depends on a set of values, and after the edit everything that does not handle the new one.
- **`walk.py`** walks a task in a real browser as several people, and checks each page at phone and desktop width. It needs no package.
- **`probe.py`** tries roles against routes, many requests at once, every page of a list, and bad input.
- **`finish.py`** compares the project with a copy from before the change: leftovers, missing translations, text in the wrong language, shared styles, weaker tests, assumptions written as rules, and extras.
- **`cases.py`** prints edge cases for 24 kinds of change.
- **Starting an app,** finding an unknown cause, proving that something is finished, and checking a release each have their own guide.
- Decision tables for data models and migrations, APIs and concurrency, access and privacy, screens, and operations.
- A building order with a finish signal for each layer.
- `scout.py` also lists the places that show only part of a list.

### Changed

- The description now covers new apps, bugs with an unknown cause, and release questions. One-line fixes and renames stay out.
- A fix is reported as: the right answer, what to do now, each cause in one line, what else it affected, and what was not run.
- The reply leaves out file lists and the skill's own words, and always names what was not run.

### Added in 2.0.0, first published here

- Seven steps, a gate before the first edit, and a table that pairs each claim with its proof.
- `scout.py` and `reconcile.py`.
- Behavior cases and trigger prompts for maintainers.

## 1.1.0

The published version before this one. See the [collection changelog](../../CHANGELOG.md).
