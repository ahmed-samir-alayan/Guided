# Visual excellence in an existing product

Use for a visual pass, a recurring component or an app-wide refinement. For a focused fix, use only the matching check. A score never substitutes for looking at the result.

Read the relevant [layout choices and optional measurement](composition.md) when the change affects the visual hierarchy. Preserve working sorting, selection, editing and recovery paths when changing layout.

## 1. Decide what the screen should communicate

Write one line before editing. “At [state], the reader must spot [object], tell [distinction] and know [next action]. Keep [recognizable cues].” Identify two elements that should recede. Save the most successful current state as a style reference and the most confusing one as the test. Keep brand, layout conventions, density, expertise level and existing input paths. Never import a fashionable design system to avoid making a decision.

## 2. Look at matched frames, not an ideal screenshot

- Compare **arrival → working set → outcome** in the actual viewport. Include a compact width, a typical width and a wide control where affected. Capture the first stable frame and the immediate state before any scroll or follow-up focus. When comparing rows, also align the same row at the same position. Never confuse those two comparisons.
- Include a sparse or empty result and the densest common state. Change one variable at a time for a theme or language claim. An emulated phone viewport is not an OS keyboard test.
- At thumbnail size, name the first three things that stand out. Compare with the sentence above. At reading size, inspect hierarchy, quiet space, alignment, baselines, text rhythm and contrast. At operating size, tap, type, sort or navigate. Verify what actually moved, stayed visible or disappeared. Check focus, pressed, selected and disabled states. Look for clipped ink, not only clipped boxes.
- For a high-value redesign, compare two small reversible alternatives on the same content if the budget allows. Vary one decision such as stronger section hierarchy vs less competing chrome. Choose by the task and state the losing tradeoff. Do not implement two full redesigns. If time is short, compare one intervention against the original.

## 3. Choose the smallest change that improves the whole composition

| Symptom | Intervention | Proof and countercheck |
|---|---|---|
| The reader has to hunt past setup information | Promote the working set. Put secondary metadata behind a named disclosure if it stays accessible. Keep critical status visible. | Count complete readable records at actual scale. Open details and revisit the summary. Never count tiny zoomed-out text as useful density. |
| A row reads like unrelated boxes | Establish a common reading edge, aligned measures, short headings, a deliberate accent and restrained separators. Underline inline links where color alone carries meaning. | Follow a non-first ID across all columns at compact width. Check the adjacent row cannot be mistaken for it. Keep all headings and field relationships. |
| Header feels louder than the task | Derive spacing, type roles and accents from the strongest existing screen. Reduce redundant panels and shadows. Reserve saturated color for meaning or the next action. | Re-evaluate with the actual logo, longest translated label, focus ring and high-contrast settings. No new visual language without a product reason. |
| Filters or empty lists overwhelm the result | Group label, count and hit area. Distinguish no matches, no data and a successful transfer. Preserve a visible route back. | One operation must produce the intended set, visible feedback and a usable next control. Re-check tab order and the next row after toggling. |
| Motion or polish slows work | Prefer stable initial geometry, avoid animating initialization and avoid repeated DOM rebuilds. Defer hidden expensive work only with a working first reveal. | Measure cold arrival, interaction, reopening and return separately. Verify retained data, focus, link targets, deep links and real detail content. |
| Arabic looks correct until a code or date appears | Use [RTL checks](rtl-arabic.md). Keep prose RTL and isolate only the meaningful technical run, including punctuation. | Test a cold wide launch as well as compact and live resize. Check actual visual character order and wrapping. |

## 4. Independent review and stop rule

For competitive or broad polish, anonymize the original and candidate in matched states. When available use two separate reviewers. Reverse presentation order for the second reader and rotate labels between projects. With one reviewer report it. If working solo say so. A reviewer should identify the task without being told which version is new. Ask for specific evidence for each dimension.

1. **Hierarchy** — Can the user find the object and next action immediately?
2. **Reading** — Is type legible at actual scale, with unambiguous names, values and direction?
3. **Composition** — Are edges, whitespace, density and target sizes deliberate and useful?
4. **Continuity** — Do state changes explain the result and preserve context?
5. **Identity** — Does the refinement belong to this product, including quieter states?

Optional for a visual experiment only. Grade each 0 (obstructed), 1 (serious friction), 2 (workable), 3 (strong, minor gaps), 4 (exemplary in observed frames). Show individual scores and disagreement. Do not fold the visual subtotal into the audit grade. No score without matched renders. Verify the original app's functionality independently.

Reject an attractive patch that misstates data, conceals a required control, breaks an input path or creates an unresolved material slowdown. Revert the costly layer, narrow it or explicitly withhold the release recommendation. Do not call faster filtering a win if opening the right record now takes longer. Save an evidence note with the changed decision, the matched screen, the counterexample and the remaining uncertainty.

## Compare the strongest existing state as well as the weakest

Keep a working example of the cleanest existing screen. Test it again after the redesign, including focus, keyboard shortcuts and the first meaningful instruction. A win in a crowded state can weaken an empty one. When a new choice adds competition, try withdrawing just that choice and compare both frames. If the high-value state gets worse, keep its prior convention. Record what you withdrew and which state benefited. Do not recycle a blind score after a further edit.

## Stress cases for high-value visual work

**A filter or shortcut that looks permanently selected.** Lay initial and filtered frames side by side without their captions. Ask which subset is active and which action clears it. Use the same state source for pressed or checked semantics, emphasis, counts and the rows themselves. Separate a persistent status color from selection. Distinguish total, executed, hidden and visible counts. Keep inactive counts readable. Exercise an action twice on label text, nested icon, highlighted code and cell padding. All should address the same record. Use the bound control or a scoped ancestor rather than assuming the event target's parent is the row. Verify after sorting and restoring a subset.

**A detail panel that opens but hides the answer.** State what the reader came to learn. A highlighted row and an open panel are insufficient evidence. On first reveal, look for both the exact identifier and the decision-bearing line, such as the actual assertion instead of setup code. Where the source supports it, extract the concise diagnostic from authoritative output as plain text, not a hardcoded example or a guess from a stack frame. Preserve access to the original full record. Test a second record, a missing summary and a longer value. Visually anchor the selected row to its detail. Check a desktop list with several open panels as well as mobile. Do not silently change expansion preferences set by a URL or the user.

**A dense reference table.** Keep real headers and row relationships. Make linked IDs unmistakable among equally dark values through deliberate contrast, shape or underline. Check space on both sides of the longest date. Prefer a labeled internal horizontal scroller over a clipped page or broken identifiers when needed. Use one quiet visual cue for scan rhythm. Verify the selected record's ID and distinguishing attributes at the destination. If the source does not supply those attributes, report the content gap. Never invent details or copy a previous record into the new view.

**An expanded panel steals width from the row.** At the smallest supported width, compare the same identifier cell before opening a detail, immediately after opening, and again after closing. Check the usable text width, line count, target position, neighboring columns and next action. Check a second open row. A stable center can hide a cell shrinking by half. For matched scroll and viewport, `scripts/visual.py` reports width and height changes alongside center movement. For unmatched samples recapture without forced scrolling or compare aligned screenshots manually. Investigate empty reserved tracks, mismatched column spans, min-content sizing and controls that appear on expansion. Keep the source association between headers and cells. Break a path at a meaningful separator before breaking an identifier. Keep zero-count controls discoverable but visually quiet. Prefer fewer readable rows to a crowded layout. Reject density gains that cost the reader the answer.

### Prove that the refinement transfers

Do not recognize only the example order number, screenshot text, timestamp, failure message, locale or dataset length. Derive text, status and counts from the same data as the view. Format dates from the source and keep its precision. Keep raw diagnostic markup and escaping intact. Prefer stable fields or text nodes over replacing matches inside serialized HTML. Protect original controls and source data. Before accepting a reusable view, try a different ID family and a second status or recorded event. If only a one-off export is in scope, explain which improvements require editing its generator to survive regeneration.

## Test what the refinement displaces

Use the [direction comparison](directions.md) when visual quality is the main job. Inspect the next target while a transient notice is still present. On a phone, count complete identifiable choices rather than isolated prices or thumbnail edges. On a spatial picker, check that labels, coordinates and the cost remain visible after repricing. Follow the winning arrangement into a short viewport and an interrupted save. Keep the original as the performance control.
