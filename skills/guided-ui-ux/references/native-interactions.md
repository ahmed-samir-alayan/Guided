# Native drafts, interruptions and event order

Choose only scenarios related to the changed interaction. Use synthetic records and protect existing work.

## Establish the evidence level

- Source review explains intent. A component renderer exercises the real state logic only where it actually runs. Record any stubbed views, clocks, stores, navigation or bridges.
- An autofocus property is a request. A call to scroll does not prove visibility. Browser emulation does not test native layout. Record OS, device or simulator, build, keyboard, text scale and input method for observed device claims. Do not infer native frame time from JS handler time.
- On device check the active field and caret, keyboard insets and safe area, bottom controls after scrolling, rotation, large text, platform Back and assistive reading order. Repeat with reduced motion. Test frame timing on a representative release build for performance claims.

## Follow one draft by stable identity

1. Start with two distinguishable rows. Open once, twice in the same update, then twice across renders. Inspect the number of visible editors, blank rows and committed IDs. Confirm the next input is reachable without another unexplained tap.
2. Enter text and submit. Try blur only, submit then blur, and a last text change in the same turn as submit. Check exactly one commit of the latest value. Test whitespace, line breaks and IME completion according to the existing input contract. Preserve multiline if required. Clear an existing title with whitespace, then blur and reopen. A saved but invisible row can lose its edit target. Check the product rules. For required names, retain the last valid title or keep the invalid edit recoverable. Preserve intentionally untitled items.
3. Start another draft. Fire an old blur or delayed callback. Delete a different row before a delayed removal settles. Check the targeted row before and after the timer, including edit during pending removal. Do not let row indices or stale closures redirect the edit.
4. If there is Cancel, test ordinary press **and** press-in → input blur → press, keyboard dismissal and interrupted gestures. A blur handler can commit before Cancel executes. Prefer one owner for the transition and idempotent completion for that draft. Avoid adding a new cancel path merely for polish. If there is no Cancel, report N/A, then verify the existing exit.
5. Reopen and check the correct scope of persistence. Include suspend, interruption, restart, denied write or sync conflict only when supported. Preserve draft recovery without persisting sensitive fields or crossing accounts.

For each sequence record event order, visible rows, durable rows if supported, focus evidence and what was simulated. A simulated race is a reproducible component risk, not evidence of how frequently a platform dispatches it. If no device is available, finish independent logic checks and explicitly leave device acceptance open.
