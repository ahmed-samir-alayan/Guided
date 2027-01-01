# Dense workspaces

Pick one relevant check below. Keep the useful context in the first view. Start with a concrete question, such as which order needs help and why. Fix the evidence a person needs to answer it.

## Live dashboard

- Record how many complete rows show the ID, value, unit and next action at each target size. Keep the main comparison and chart labels intact. Test both a long queue and a short filtered set. Before clicking, can someone tell which field sorts and which control filters? Distinguish available, sorted up, sorted down, filtered and cleared. Use a quiet cue tied to native state, field-specific button names and a visible keyboard path. Avoid duplicate icons, permanent highlights or a new document-wide observer for cosmetic state. Preserve focus and status meaning.
- Compare a restrained hierarchy change with a compact layout. Treat panel positions, edit handles and row sizes as owned by the product's layout engine. When authorized, use the native grid model. Reflow by actual row bounds and panel type, preserving user order, units and reading direction. If only CSS is available, preserve geometry or use a reversible change only where the entire expected structure is confirmed. Fail back to the native grid on other arrangements. Never fake extra rows, scale text out of legibility or stretch the hit area away from a control.
- Move the table above the charts, hide a panel or change a title on a disposable copy. Check matched panel identity, visibility of the next action, neighbor heights and complete rows. Reject overlaps or lost rows against the same arrangement unless a documented user benefit justifies reduced density. If rearrangement cannot be tested, leave grid geometry alone. Recover space from excess chrome first. Compare resulting IDs after sort, filter and reset. Test keyboard focus and reopening the menu. Test the last change.

## Editor

Keep drawable or editable content unchanged. Visually separate tools, workspace and live selection. Keep a quiet hierarchy with one clear current tool or page. Test docked and collapsed layouts. Open the inspector on the narrowest layout. Inspect the far edge, close it and verify the selection and undo history. Check the same content, colors and connector endpoints after redo.

## Optional geometry evidence

Import sample from scripts/capacity.py in a sync Playwright test. Supply stable selectors for peer tiles or data rows and their essential cells. For example, use sample(page, '[role=row]:has([role=cell])', '[role=cell]', 6) when all six fields are required. Compare inFrame indices, missing peers, overlaps and overflow in matched frames. Verify record IDs separately. A virtualized table only mounts a subset. Indices refer to DOM order in this sample only. Intersect inFrame with checkOverflow for in-view peers needing content review. One clipped cell flags its entire peer. Inspect offscreen peers after scrolling separately. Treat absent, partial or unverified results as gaps. Three centerline hits cannot certify readability. Confirm with screenshots and actual interaction. Use measurements only in tests.
