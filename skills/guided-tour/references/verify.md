# Verify and review

Load this for a review, or when the auditor reports findings.

## What each check can prove

| Check | Proves | Does not prove |
| --- | --- | --- |
| `check_anchors.py --tour FILES --src DIR --locales FILES` | Anchors and keys still exist in source. Fast, good for CI | That they are visible or right |
| `audit_tour.py` | Target, card, ring, controls, contrast, focus, exit, cleanup. That labels in the text are on the screen and not covered. Skip, a second run, acting early, Cancel, Escape on a menu, motion | That the text is true, or that the look suits the app |
| `audit_list.py` | A checklist or what's new, also built by hand: state in words, exact landing, ticks and unticks, reload, Hide, second device, roles, refusal, finish | That the words are true |
| The app's real result (row, message, record) | The task works | That learners understand it |

The auditor presses real controls. Point it at a test environment. `scripts/guided_browser.py` is shared code, not a command. `scripts/survey.py` prints the page facts alone, for a second look at one state.

## Read a finding

Each finding prints its fix. These need a second look:

| Finding | Usual cause |
| --- | --- |
| `step-opens`, `replay` | The step before never finished, the target never came, or the first run used something up: a hidden button, a flag, a filled form |
| `label-on-screen` | The text paraphrases a label, the label is in another state of the page, or a list is empty. If the words are a name and no label, put them in no quotes and no capitals |
| `named-visible` | The card hides a control its own text names. Shorten the text, or ring that control too |
| `claims-after-skip` | "Your report is saved" after Skip practice. Use `after` |
| `blocked-look` | A host button class with no style for `aria-disabled` |
| `flashes`, `blinks` | The card showed at several places on the way, or vanished while the app redrew its rows |
| `follows-item`, `undo-leads-back` | The guide points at a place and not at the item. Use `subject`, `item`, and `after` |
| `card-click`, `card-closes-popup` | The app took a press on the help for a press outside |
| `result-visible` | The new row is below the fold, under the card, or filtered out |
| `early-action` | A later practice was done while its control was already ringed, and the tour did not follow. Use `watch` or `doneWhen`, or join the two steps |
| `target-unique` | Two visible matches. Add `data-tour` to the right one |
| `card-off-target`, `target-clickable` | Text too long for the space, a dim layer that takes clicks, or a sticky bar |
| `ring-on-target` | Wrapper targeted, or a layout change that nothing re-measured |
| `focus-kept`, `focus-returned` | A control was removed while focused, or the launcher sits inside a closed menu. Use the menu button as the launcher |
| `nothing-left`, `page-restored` | Cleanup missed a path: route change, unmount, or error |

## Failures to try

Try the rows that apply. The first two depend on your app every time. The bundled engine's own tests cover the rest, so try those only with another engine or after changing it.

| Try | Expect |
| --- | --- |
| Save fails, then works | The draft stays. The step stays. One success moves one step |
| Exit during a save, reopen the step, let the old save finish | The reopened step does not move |
| Act early: save while the card explains the fields, or cancel the form | The tour goes to the step that fits |
| Skip practice | Task state is unchanged. No later card claims a result |
| Finish, then start again | It reaches the end a second time |
| Delete the target from the page | Try again and Exit appear. No ring on empty space |
| Rerender or replace the target | The ring moves to the new one |
| Open a menu, press Escape twice | The menu closes, then the tour |
| Switch language mid-step | Same step, new text and side |
| Keyboard only | Start, practice, go back, leave |
| Zoom to 200%, or a real phone keyboard | Target, instruction, and exit all reachable |
| Start the tour from each launcher | The right chapter opens. Focus returns to that launcher |

The check fails a save, and answers one late, when the save uses the network. For a save inside the page do these two by hand.

If you changed shared tour code, walk one older tour too.

## Review without edits

1. Leave no trace. Use `guide.py start` (no `--into`) and `audit_tour.py` with `--serve <folder>`, or with `--run "<start command>" --app <folder>`, which runs a temporary copy and stops it. Start nothing inside the project yourself. Before replying, list the project's files and confirm that nothing is new or changed.
2. Walk the tour as a new user, then run the audit with `--all`. For a tour that is not one of the known engines, give the config `{ "card", "ring", "next", "exit" }` selectors and list every step with its target. If the app cannot run, read the code, mark findings **inferred**, and say why it could not run.
3. An early fault hides later ones. Check each later step on its own: read its target and text in the code, and compare them with the survey, in the state the step needs. Look for a label that differs by one word, a target that is still hidden at that moment, and a menu that shares the Escape key.
4. Say only what you saw. A fault you read in code and did not see happen is **inferred**.
5. List findings by harm: first what stops people from finishing, then what misleads them, what breaks the app, and looks. Give the step, what happened, what should happen, a short fix, and the evidence.
6. Say what is good and should stay. "No change needed" is a complete answer when the evidence supports it.

## Keep a record

If the project already keeps tour notes, add one short entry. Start no new document unless asked. For a second round, repeat the same checks at the same size and data, and report better, same, or worse.

Call a tour effective only with real learner data. Report finished tours and finished tasks separately.
