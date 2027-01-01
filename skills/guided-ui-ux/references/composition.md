# Visual direction for an existing interface

Use one relevant section at a time. This is a decision guide. Preserve the product's distinctive conventions and prove the outcome using [matched states](visual-excellence.md).

## Before styling

Name the job in eight words or fewer. Mark the object, the decision and the next action on the actual current screen. Pick two cues that make it recognizable, such as the paper edge and accent, or the toolbar and split view. Note what should remain quiet. Spend the first change on a relationship between elements. Moving the label closer to its value often helps more than changing the value's font.

For visual refinement, follow [two design directions](directions.md). Reserve brief render time for two structures before committing to one. If one is missing, report the missing comparison.

At small scale, identify the first three shapes you see. At real scale, read the longest label and a second value without panning. In motion, switch to the next state without moving your finger or losing the selected object. Repair the first failed comparison before adding detail.

## Choose by the reader's work

### Compare many records

- **Compare one entity across measures.** On a compact screen, try a single full-width name or reference line above aligned metric columns. Place the value above its supporting count. Keep the same column order across rows, including RTL. Show the active sort with text or an arrow and programmatic state. Give exceptions contrast and leave ordinary rows quiet. Test a low, medium and high value together. Ensure headings still identify the values after scrolling.
- **Scan one measure down many rows.** Prefer one line per record, an anchored name, tabular numbers and a legible selected column. For wider grids, use an intentional scroll boundary or a column control. Reserve room for at least the complete priority comparison. Check the first and last positions, including sticky edges. Never let part of a value look like the whole value.
- **Keep capabilities during reflow.** Record every sortable field, independent count, link and action before hiding headers. A hidden sort needs an equivalent path or a deliberate, disclosed scope decision. Make it operable by touch and keyboard. Try a second field, a second search, no results, a deep link and Back. Verify text, matching IDs, order, visible indicator and focus together. Prove counts and percentages mean what their labels say. Preserve the original data source and native table relations.
- **Keep it fast.** Prefer a single representation of each record. Start with CSS layout over duplicated mobile markup. Reuse existing handlers and row identity. Defer expensive work until it is needed, including custom sorting preparation. A large sticky layer, per-cell decoration and content measurement can be expensive. Profile, then keep only what helps. Test load and interaction separately.

### Finish a small everyday action

- Keep the first action evident even on an empty list. Use an identity cue already in the product to tie together entry, completion and selection. Align the leading control, reading edge and trailing tool area across empty, mixed and filtered states. Make every visible icon specific enough to distinguish edit, remove and clear. Keep the primary action unmistakable without repeating it in a banner.
- Inspect zero, one, several and filtered-to-zero separately. An empty surface should explain the first possible step. Save edit guidance until editable content exists. When creation has a labeled button, avoid a second decorative plus that looks tappable. Test the apparent action under the pointer. Check whether the hero, action or selected state wins attention. Preserve distinct useful shortcuts. Keep instructions reachable with the keyboard open, and never cover the next action.
- Give the task title enough room before making the action area wider. Test a normal sentence, a mixed-direction reference, repeated titles and an unbroken word. Break at words first. Let content determine line direction. Keep editing and display in agreement and keep neutral punctuation attached to the correct token. Avoid squeezing titles into a narrow strip of short lines.
- Use completion, partial selection and active filter as three distinct states. Keep completed text readable. Clear only the named subset. A delete action must be accessible without hover. Verify two successive keyboard activations without refocusing, edit cancellation and focus after row removal. Show why a filtered state is empty and how to leave it.

- In a short viewport compare the vertical position of the first row, complete rows above the fold and lines of support text. Keep the title recognizable at a smaller size before cutting task text. Compress repeated instructions and attribution spacing while preserving controls, ownership, storage warnings and accessible help. If the previous version reads better for the same task, keep its spacing.

### Write and review a document

- Keep the writing canvas visually primary. Group file actions separately from view modes. Let a user recognize the active mode and how to exit it. Put a clear Save action or state within reach. Give secondary tools an accessible route on narrow screens. Preserve the familiar desktop relationship between source and preview. On phones, prioritize a readable pane and an obvious reversible switch over two narrow halves.
- Give reader and writer deliberately different type roles. Reserve monospace for source or technical text when appropriate. Tune Arabic fallback, measure, leading and heading spacing on real content. Keep bullets on the correct side of each paragraph. Test Arabic followed by an English paragraph, a date, an ID with punctuation, a quotation and a code block. Verify the caret, selection, undo, plain-text copy and output independently. Do not insert invisible control characters into saved text to make the preview look right.
- Inspect the light and dark versions of the working view and the confirmation overlay together. Verify keyboard and touch access at 320 px. An overwrite dialog must clearly name what will be replaced. Verify Cancel, approved save, reload and failed persistence. A failed write keeps the current draft, preserves the old copy, offers recovery and cannot display a success message.

### Challenge the writing surface

A rendered Arabic line can look correct while the editor maps the pointer to a different character. Exercise the editable surface itself after changing direction, fonts, token wrappers or wrapping. Preserve the editor's own model of text positions. A CSS change to rendered lines can disagree with cursor calculations.

1. Use a disposable copy. Keep the exact initial plain text. Pick one distinctive interior glyph in a date, an ID between Arabic words and an ordinary word as a control. Record its two adjacent insertion boundaries in the source before clicking. Use the same indexing convention throughout.
2. Click the glyph in the visible editor and type a unique marker through the keyboard. Compare the entire resulting text with the two allowed outcomes. Inspect the caret and selection. Undo and compare the entire original. Repeat after a resize. Do not force the caret programmatically for this test.
3. Run the same check on the original to separate an inherited defect from a new one. A wrong insertion blocks the affected editing claim even when the preview reads well. Roll back a change that introduces a miss. Prefer a supported editor direction feature over overriding generated line DOM. Mark ambiguous targeting, unavailable source mapping, untested IME or an inaccessible pane explicitly.

The optional check below evaluates captured strings locally. The caller supplies the glyph positions and actual edited text. It does not drive or verify a click. Use Python string offsets, translating UTF-16 offsets where necessary. Choose a simple single-code-point glyph away from combining marks, ligatures and wrap boundaries.

```python
from composition import check_insertion
text = "راجع QA-27 مع سارة"
i = text.index("A")
print(check_insertion(text, "راجع Q~A-27 مع سارة", "~", (i, i+1), text))
```

When the product has a repeated control surface, a writing canvas or a time axis, use the matching [continuity check](continuity.md). Keep one hierarchy from arrival through recovery. A change that looks stronger in the middle can still harm the empty or failed state.

## Transfer to other surfaces

Identify the bottleneck first. In a multi-step form, keep the action landing area stable as help and errors appear. Test a longer translation and a focused field with a software keyboard. On a map, preserve the destination, legal attributions and essential controls as a sheet moves. Offer an accessible list where available. On a media page, lock image proportions and reserve the caption region before loading. Check the no-art state. In a live workspace, hold selection and the reading position when updates arrive. Do not announce each small change. Use the checks in the relevant platform references. A different task deserves a different composition.

## Finish with one deliberate pass

A strong screen has a recognizable point of view in its reading order, alignment and typography. Follow repeated leading and trailing edges with your eye. Check the difference between spacing within a group and between groups. Compare emblem size, corner treatment, icon stroke, numeral baselines and line endings. Retain one useful distinctive detail. Remove ornament that competes with the work. Use the original language, visual vocabulary and component system unless the brief requires a change.

Use the optional local browser helper when several controls compete for the same width. Import from the skill's scripts directory in an existing sync Playwright harness. Pass only synthetic selectors. The helper does not drive the browser.

```python
from composition import sample_group, compare_groups

anchors = ["#query", "thead th:nth-child(2)", "tbody tr:first-child a"]
before = sample_group(original_page, anchors)
after = sample_group(candidate_page, anchors)
print(compare_groups(before, after))
```

Each anchor's box is left, top, width and height in CSS pixels. Edge gaps are physical left and right. Font size is the selected element's computed size scaled by the visual viewport. Compare effective scale separately when repairing an oversized page. Match locale, state, logical targets, viewport and scroll first. Outputs flag possible lost controls, clipped first-frame space, changes of text direction and obstruction. A hidden original control may have a valid replacement. A fully visible box can still contain unreadable text. Pointer-transparent overlays can cover an element even if hit-testing reaches it. Compare same zoom and device profile. Check the nested scroll positions manually. Read layout only after settling and outside timed intervals. Check the actual pixels and use the control. The helper is unsuitable for canvas, transformed ancestors, nested frames and shadow roots. Empty flags are not an accessibility or visual pass.

## Evidence before sign-off

In a mock write failure, prove the failure happened. Capture the count of actual rejected writes, the visible recovery action and the state of both the live draft and the previous saved value. Zero attempts is inconclusive. Test another activation path before blaming the app. If a modal transition changes the result, keep a separate fast-input case as well as a settled case. For repeated values such as equal totals, use an additional disposable fixture with distinct values to challenge a new sort path. Keep test fixtures out of production and separate supplemental findings from the scored run.

Use `scripts/composition.py` and `scripts/landing.py` when you need to inspect matched visible geometry or check whether the result and next action land in the first frame.
