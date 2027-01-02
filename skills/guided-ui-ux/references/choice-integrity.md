# Selection, feedback and persistence

Use when a choice can target the wrong object, disappear behind a filter or look committed too soon. Acknowledging the gesture, changing a draft and saving it are different events.

## Freeze a small, meaningful case

Pick a non-first option among near duplicates, one already chosen, and an unrelated one. Work with opaque IDs in a disposable fixture. Record the starting sets and what one action must change. Preserve the product’s vocabulary and the owner of the write. In a free-text field typed custom values can be valid. Establish its contract before enforcing membership.

1. **Find** with sequential keys and a non-keyboard input event such as paste. Try clearing, a different query with the same result count and zero matches. Check the actual value and options after each. If async, deliver the older result last. Distinguish the result list, highlighted option, chosen values and durable values.
2. **Choose** the second match, press Enter and compare the exact label and ID. With no match do not invent a selection. While IME composition is active do not commit on the composition Enter. Expose a keyboard path, native selection semantics or the appropriate accessible pattern. Verify a real touch path separately. Do not break normal form submission outside the picker.
3. **Opposite side**. Filter the destination so the incoming record would be hidden, then add, reverse and repeat. Include a multi-selection and removal where applicable. Respect filters, or visibly explain a purposeful reset. Test keyboard, button and alternative entry paths against the same outcome. Prefer one transition. Do not silently drop a hidden selection.
4. **Bulk**. Specify exactly which records the label means, such as “Add 12 matches”. Include a hidden sentinel. Check affected IDs and count in both directions. Require explicit product support for all pages. Keep ordinary and empty states usable.
5. **Commit**. Check the actual request, server result and fresh read. If applicable test failure, retry, Back, discard and reopening. Keep the draft on failure. Inspect a sibling consumer of any shared primitive, even one that starts with different preselected values. Record pre-existing gaps separately and avoid unrelated changes.

## Challenge the shortcut boundary

Whenever an editable filter shares arrows or Enter with a record action, highlight a real non-first match, place the caret inside the query and extend the text selection with Shift plus an arrow. Try the platform’s word and line navigation modifiers, composition and repeat when supported. Check the caret or selected range **and** the underlying membership after every action. A moving caret alone can mask an accidental addition. Repeat from a removal field, if present. Keep native text editing and platform shortcuts available. Preserve explicit product shortcuts when documented. Recheck the unmodified command against the highlighted ID and check that a form shortcut outside the picker still works.

## A receipt a user can read

- Capture the first usable frame after moving one item **before any test scroll, locator action, focus change or navigation**, then once settled. Can a person identify what changed, where it went and whether another step remains? Counts alone can hide a wrong choice. Use a concise, localized nearby status with a recognizable name or scope and count. In a staged form make the remaining action explicit, e.g. “Edition 193 added to selection. Save to apply.” Update or clear the message on reversal, discard, confirmed save or failure. Avoid duplicate announcements and unnecessary banners when existing UI already communicates this.
- Preserve the task position, usable next Tab, a visible focus indicator and a readable distinction in both themes. Check wrapped labels at the smallest relevant width and keyboard obstruction on device. Ensure a live status announces once without stealing focus. Inspect actual screenshots. Inspect a newly added control in its disabled and active states. Keep the existing spacing and hierarchy.
- Optional web evidence with sync Playwright. Import `inspect_feedback` from `scripts/feedback.py`. Pass a unique status locator, expected identity, then optional expected next step as separate strings. Use synthetic strings. This is case-sensitive substring matching after collapsing whitespace. Include distinguishing boundaries or compare the full expected message separately. “193” can occur within “1930” and “Save” within “Saved”. A match cannot establish meaning. A positive geometry result does not prove contrast, absence of occlusion, correct data or spoken output. Check a wide view and a narrow one. Measure both input and resulting action when optimizing. A faster filter can move work onto selection.

## Review the whole result, not only the message

Compare a short list with one more item than fits. At match, transfer and reversal, inspect the source, transfer controls and destination together. Can the user review the changed row in the actual selection? Check scroll within the list as well as page scroll. Keep the selected record easy to locate without a focus jump. Preserve context when a destination filter intentionally hides it. On compact surfaces, reclaim genuinely idle space where useful. Keep a stable action location so a repeated tap never hits a different action. Recheck for layout shift.

Distinguish a query that never matched from a list exhausted by a successful move, a truly empty collection and a destination hidden by its own filter. Avoid a prominent generic “No matches” beside a success message. Prefer a concise next step, scope-aware action label, readable counts by the headings and a clear way to reset a filter. Verify undo or removal, disabled controls, dark mode and a sibling width after any density adjustment. Compare the full composition before crediting visual polish.

## Decision

Record requested ID → highlighted ID → visible feedback → pending set → sent set → reloaded set. Wrong IDs, data loss or a false saved claim block release. Treat a true but hidden result as a separate visibility defect. Keep working behavior, and spend remaining time on the most consequential gap.
