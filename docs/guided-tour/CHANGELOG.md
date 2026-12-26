# Changelog

## 3.0.0 (2026-12-26)

Version 2.0.0 was never published. Everything listed under it below reaches you with this release.

### Added

- `guide.py start` and `guide.py check`: one command that reads the page, copies the engine, writes a draft and a worksheet of questions, and one that refuses until they are answered and then proves the guide.
- Eight modes, such as `/guided-tour audit`, and a table that picks the right pattern before a tour is built.
- Help in the page: a strip beside the target for tasks, on phones, in panels, and on busy screens. The floating card stays for a look around on a wide screen.
- `subject`, `item`, and `ways`: the guide follows the item the person took, names every way to act, goes back on Undo, and says so when somebody else took the item.
- Help controls stop click-outside handlers on the document. Load the engine before any window-level capture listeners that need the same protection.
- Checklists read the app's own rule, show waiting and other people's items in words, land on the exact section, and can keep Hide with the account. `audit_list.py` proves them.
- Guides built by hand from the app's own parts can use the same check.
- Form steps with `fields`. The highlight follows the field in use, then points at the button.
- `after` and `otherwise`, so that no card claims a result after Skip. After a skipped practice, stops that can no longer show are passed over.
- `region` for canvas, charts, maps, and same-origin iframes. `missing` for words about an empty list.
- Motion: the ring glides and reshapes on springs, moved by `transform` only. A calm fade under reduced motion. A success moment, and a shake when Next is blocked.
- Haptics for Android browsers, off by default.
- Hint with a beacon, nudge after a repeated mistake, checklist, and what's new, with rules against nagging. The what's-new generator binds to its own launcher and checks the draft before audit.
- A one-file engine that works from a `<script>` tag and from `file://`, and the script that builds it.
- `survey.py`: labels, selectors, hidden parts, twins, risky actions, look, and a draft stop table.
- `--run` and `--app`: scripts start a temporary copy of the app and stop it, so a review leaves nothing behind.
- SwiftUI and Flutter templates with tests. Guidance for Compose and React Native.
- References for 66 interface elements, patterns, motion and haptics, measuring, and native apps.

### Changed

- The card places itself by what it would hide: the target, open popups, the field in use, controls that its text names, and other fields of the form. On a small screen or with an open keyboard it gets shorter.
- A blocked Next looks blocked, also with the app's own button class.
- A form that closes while its save is still running is no longer taken for a cancel.
- The default card has a finished look, follows a dark page, and shows progress on its edge.
- The auditor checks labels in the text, covered controls, false claims after Skip, a second run, Escape on an open menu, Cancel, failed and late saves, presses on the card, repeated numbers, and motion. Each finding prints its fix.
- One hint shows no count and no second way out. A subject that moves into a hidden tab has a regression case, and the auditor detects an app redraw that replaces the guide.

## 2.0.0 (never published)

### Added

- A tour engine in `assets/`: opt-in start, practice steps that wait for the app's real result, Skip practice, Back, recovery when a target is missing, right-to-left placement, live language switch, reduced motion, and full cleanup.
- `watchOperation`, a helper that ignores the result of a save started before the tour was reopened.
- The tour follows people who act early. A later practice done ahead of its card moves the tour on, a cancelled form leads back to opening it, and a practice already done is passed over.
- `doneWhen`, for practice whose result shows on the page. `ready`, which keeps Next off with a reason until required fields are filled.
- `scripts/audit_tour.py` and `scripts/tour-audit.js`: walk a tour in a real browser and check every step. They also read driver.js and React Joyride tours. One size runs first, and the rest follow when it passes.
- `scripts/check_anchors.py`: finds steps whose selector or translation key is gone.
- Short guides for apps that already use driver.js or React Joyride.
- A bilingual demo, automated tests, six behavior cases, and 24 trigger prompts.
- Claude Code setup and a migration step from the old `guided-ui` ID.

### Changed

- SKILL.md is now eight numbered steps, a stop table, one worked example, and a list of real traps.
- The three long reference files are now six short ones. Each says when to open it.
- Progress counts the cards a learner sees, so no two cards share a number.
- Tours aim for about four stops. Longer lessons become chapters.
- When someone is typing in the app, closing the tour leaves focus in that field. The same holds for a menu button they were using. Otherwise focus returns to the launcher, as before.

### Removed

- The section on learning from a trial, which was about improving the skill and not about building tours. Its method for counting correction rounds is now in [validation](VALIDATION.md#comparing-versions).

## Guided collection 1.1.0

- Align the package, examples, and documentation paths with the Guided Tour name. Install and invoke the skill as `guided-tour`.

## Guided collection 1.0.1

- Rename the public skill title to Guided Tour. Existing install paths and the `guided-ui` ID continue to work.

## Earlier updates

- Apply the Ivory & Sun Gold family banner and clarify author and family links.

## 0.1.0

- Overview, task walkthrough, and deep tour guidance for web apps and browser extensions.
- Guidance for host-matched styling, accessible focus, live locale changes, and narrow layouts.
- Checks for failure and retry, stale results after reopening, and native popup lifecycle.
