# Validation

## Version 3.0.0

Web, motion, and native harnesses rerun on 26 December 2026 with Playwright Chromium on macOS, Xcode with an iPhone simulator, and Flutter. Visual and practice rows record the earlier release preparation.

| Area | Evidence |
| --- | --- |
| Engine | 57 behavior tests and 26 tests on hard elements pass, on the modules and again on the one-file build. They cover forms field by field, a calendar and a list that nothing links to their field, a virtual list, sorting by drag and by button, a canvas region, an iframe, a drawer, dialogs, skip, late results, short screens, and more. |
| Help in the page, items that move | 16 tests on a board with drag, a button, a sliding drawer, a calendar that closes on any press outside, and a redraw every 0.4 seconds. The strip covers nothing, follows the item, goes back on Undo, stays in every frame, and can reveal an item moved to a hidden tab. |
| Checklist proof | 5 tests against an app with accounts, two roles, and one rule on the server. A sound list passes, and 7 planted faults are named, such as a tick from a press alone or a gray button for the wrong role. |
| Hint, nudge, checklist, what's new | 17 tests, including the rules against nagging and refused storage. |
| Survey and running a copy | 11 tests. A server that writes a pid file and a log left nothing in the project and was stopped. |
| `guide.py` | 14 tests, including a what's-new draft and its dedicated launcher, from the first command to a passing check. It refuses an open question or TODO, stays light for one hint, and copies nothing when the app has a tour library. |
| Auditor | 22 tests. It passes sound guides and flags planted faults such as a guide replaced during a redraw, a label that is not on the screen, a false "saved" after Skip, a second run that gets stuck, and a late save that moves a new guide. |
| Anchor check, one-file build, demo | 6, 4, and 1 tests. The demo passes at 1280 x 800, 360 x 640, and 320 x 568, in English and Arabic, light and dark. |
| Motion | On a page with 1,500 table rows, the 95th-percentile frame interval was 16.7–16.8 ms at 1280 px and at 360 px with 3x pixels. The six profiles recorded 1,543 frames with four late frames, all under CPU slowdown. |
| SwiftUI template | Builds in Swift 6 mode with warnings as errors. 5 interface tests pass, one of them Apple's accessibility audit. |
| Flutter template | The analyzer is clean and 9 widget tests pass. Also looked at in an iPhone simulator, light and dark. |
| By eye | Screenshots at 320, 375, 768, and 1440 px, light and dark, English and Arabic. |
| Practice runs | The path in `SKILL.md` was followed on three small apps: a seed exchange in two languages, a tool library on a phone, and a shop checklist. What misled the author was fixed. |

Run the tests from the repository root. They need Playwright for Python and its bundled Chromium:

```sh
python3 tests/guided-tour/run.py
GUIDED_NATIVE=1 python3 -m unittest discover -s tests/guided-tour -p test_native.py   # slow: needs Xcode and Flutter
python3 tests/guided-tour/measure_motion.py                                            # frame table, on a quiet machine
```

**Not verified:** Safari and Firefox. Real phones, so also real vibration and a real soft keyboard. Real screen readers. A browser extension popup closing by itself. The Compose and React Native guidance, which was read from official documentation and not run. The behavior cases in `evals/` have not been run with a model, and the final version 3.0.0 has not been compared with an earlier one. An earlier 3.0.0 build was, in blind runs on two hard apps: no gain over a model with no skill (small model 18 of 32 against 17, strong model 26 against 27). The help in the page, the item that is followed, and the checklist proof came after that.

[`evals/coverage.json`](../../skills/guided-tour/evals/coverage.json) lists 83 situations, where each is handled, and its proof. Seven have none yet.

Load the tour engine before window-level capture handlers if those handlers must ignore guide controls. The tour can stop a press on its controls before a document handler runs, but cannot undo an earlier window handler. For content in closed menus, configure an explicit opener and test the menu's actual open, selection, and Escape behavior.

## Version 1.1.0 and earlier

These checks describe the first release candidate, which had instructions only.

| Area | Evidence |
| --- | --- |
| Extension preview | Launched an Arabic tour, opened a chapter from the index, inspected the rendered card and spotlight, and verified that exit restored launcher focus. |
| Narrow bilingual layout | Switched the chapter index between Arabic and English in a 336 px browser fixture. Checked horizontal fit, matching corner radius, and clearance around Save. |
| Keyboard interaction | Used Enter, Tab, and Shift+Tab across the host form and guide. Verified that Escape closed the host menu first and a second Escape dismissed the guide. |
| Delayed save | A failed save preserved the draft and step. Retry completed the task. An earlier save result left the reopened tour's step active. |

## Comparing versions

To compare two versions of the skill, give each the same request and starting files in a fresh session, and set the pass conditions before reading either result. Count correction rounds after the first delivery. A round ends at the next revised delivery, so several corrections sent together count as one. Count an unresolved fault each time it returns, and keep new scope and routine approval out of the count.
