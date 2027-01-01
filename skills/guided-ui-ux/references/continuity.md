# Make refinement hold up during use

Read the one applicable section before the first layout decision. These are patterns to test with the product's own content, not requirements to add controls. Keep the strongest original state as a matched reference.

## One repeated action

When the whole product is one tool, put the visual detail into the thing being manipulated. Sketch the shortest path between current value, active choice and next action. Use a stable reading edge for changing text, reserve the operation line, distinguish primary and recovery controls by position, ink and weight. Preserve recognizable geometry and one characteristic detail. Spend no vertical space on a second title or a persistent tutorial when the tool already explains itself. A decorative label, mark or band earns its space only if the working state stays as clear at the smallest height.

At the shortest supported height, render a blank state, an intermediate choice, a long value, the result and a recoverable failure. Compare hand position between them. Check for hidden or visibly rounded information. Use full precision where required and mark approximations. Never silently truncate a significant digit. Do not replace trusted domain logic for a styling pass. Test a second action directly from result and error states.

Check both shortcut and button paths. From neutral focus, enter values and submit. In a fresh session, navigate with **real Tab presses** to a non-submit button and activate with Enter, then Space in a separate run. Confirm one intended result per activation. Programmatic focus after a click can exercise a different mode. Keep the documented behavior of text fields and IME composition.

## Writing and reading

Give the title and paragraphs a shared optical edge within each direction. Match Arabic and Latin apparent weight and line spacing. Inspect an actual short note, not just a long article. Leave enough canvas for writing and keep secondary controls quiet. A persistent state indicator should not create another toolbar row or move the draft in response to every keystroke. Show the difference between a saved draft, a local export and unsaved work. Verify that the export dialog remains usable at narrow width.

**Distinguish three moments.** Inspect a preloaded mixed token. Insert a different one of the same shape between Arabic words in a new paragraph without a keyup, then inspect while still focused and after reopening. Compare glyph positions, separators and exact source. Try native paste when available. A synthetic insert is only a proxy. A loaded-page fix can leave fresh text reversed. Do not mark the live case resolved by a reload. Prefer native per-block direction and editor-supported isolation. If fresh rich-text decoration would disrupt composition or undo, preserve the text and offer a tested reading surface or explicitly disclose the gap. Never inject direction characters into source just to force a screenshot.

Use the [placement and undo test](composition.md#challenge-the-writing-surface) on a date, an identifier and an ordinary word. Monitor input and composition completion, avoid expensive whole-document reconstruction per keystroke. Verify a rejected write only after observing the attempted write. Separately change the persisted revision behind a live draft in a disposable context. Check that neither author silently loses their work, and that any advertised retry actually recovers once storage returns. Do not silently overwrite the second revision on retry. Avoid a read-then-write race on shared production records by using the storage system's existing revision semantics.

## Time, schedules and RTL navigation

Distinguish the date the user chose from the first date in a visible range. Decide whether next means next period or next item. Respect the product's documented rule for shorter months. Confirm both arrows and labels in RTL. Check a move forward and back followed by a change to a narrower view. Use a second seed away from day one and one near a month boundary. Verify an independently known event after the switch. A manually corrected view is a separate assisted outcome.

On compact screens test a narrow switcher above a legible grid versus a list with a deliberate return to the grid. Preserve existing views and direct links. Keep period title, selected day, today and active view visually distinct. Use the space saved from repeated labels for time and subject together. Inspect a dense day, adjacent month and sparse day. An overflow count needs a reachable way to inspect all events. Avoid changing the selected interval on resize. Keep each time with its meridiem and its own item. Distinguish repeated titles by day and occurrence time, even when the count is unchanged.

## Inspect the final painted state

- After switching, read the selected control in the actual image. Sample normal, active, hover-on-active and focused states after the library finishes applying its own classes. Compare computed foreground against the actual painted background. Check white-on-white, transparent text, faint outlines and partially clipped words. Keep an explicit redundant active cue. Verify selected semantics separately.
- On a short screen, cut repeated chrome before reducing meaningful text. In a dense tool use a strong gutter or shape boundary, an unmistakable selection and a result anchored to its context. Keep the previous expression visible when useful. Let a long value use the available line before shrinking. Verify high precision, rounding, and stable positions. In a sparse writer integrate a recognizable, quiet detail into the manuscript's existing alignment and give important status a stable compact home.
- When two different items share a label, compare their individual times in the selected day. Confirm the visible list starts usefully even if scrolling is necessary. With a cursor at the end of a month, preserve the intended day separately if product semantics call for returning to it after a shorter month. Exercise explicit selection after navigation to avoid a stale remembered day.

## Catch a correct result outside the visible area

Before calling any helper that scrolls, screenshot the settled arrival state and locate the requested objects by stable ID. For a specific destination, count how many **complete** requested rows are in the intersection of the viewport and its scrolling ancestors. Check whether a sticky band covers a value. Verify that labels, values and controls are painted, unobstructed and individually readable. In a right-to-left row, test the order of start and end together using their positions. Correct digits inside each separate time do not prove that the interval reads in the intended order.

Preserve a working baseline. If a specific selected object falls below unrelated content, use the component's supported scroll alignment on deliberate entry, ideally within its own container. Leave an ordinary browse view at its expected starting point. Avoid jumps on refresh, ongoing typing or resize. Do not steal keyboard focus. Verify that both earlier and later records remain reachable and that a manual scroll is respected. Record the state before scrolling and the eventual result separately. A later assisted success cannot erase an initial miss.

## Optional local evidence

Use scripts/continuity.py only with disposable test data. For a compact ASCII technical reference, pass three samples from scripts/visual.py inspect_token and independent booleans for raw equality, insertion and undo to token_cycle. A wrap or missing sample needs inspection. The script returns no source strings. A matched result covers only these samples. For a destination check, pass same_destination two nonempty lists of distinct occurrence IDs from independent expected and observed sources. Equal counts, repeated titles or two copies from the same model are insufficient. Check chronological order, text, visibility and reachability separately.
