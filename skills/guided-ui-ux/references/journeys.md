# Journeys and failure matrix

Most serious UX defects appear only when something goes wrong. Test them on purpose.

## Write actions

For every save, send, delete, upload or purchase, record what the user sees and what was actually stored.

| Condition | How | Expected |
| --- | --- | --- |
| Server error, offline | `fault.py` | No success wording; input kept; reason and retry offered |
| Slow, repeated press | `fault.py` | Immediate acknowledgment; one write; no early success |
| Success | a real fixture write | Appears after confirmation; data survives reload |
| Leave mid-request, Back, refresh | by hand or a Playwright script | No duplicate, no false state on return |
| Invalid input | by hand | Error next to the field, announced, other values kept |
| Destructive or disruptive action | by hand | Consequence named; confirm or undo |

On disposable local fixtures use `fault.py URL --fixture`. Treat its signals as leads. When confirmed, `FALSE-SUCCESS`, `EARLY-SUCCESS`, `LOST-INPUT` and `DUPLICATE` are blockers; `BLOCKED` signals pointer interception; `SILENT-FAILURE` and `NO-PENDING` are friction. `UNVERIFIED` means coverage is incomplete (no network write, validation, or navigation): find out where the data goes. Disabling a button helps the UI, but the server still needs idempotency for retries.

`fault.py` answers non-GET requests itself. It does not cover GET-based mutations, WebSockets or browser storage.

### Probe intent before improving feedback

- Change each consequential field independently and compare requests. If the values never reach the service, name the dropped choice and confirm the contract. Avoid suggesting the operation included data that was never sent. Record whether changing a disabled or hidden field is supposed to matter.
- Test absent, blank, whitespace-only, long, pasted, mixed-script and boundary values when relevant. Preserve intentional whitespace in free text. Required content should be meaningful under the actual rule.
- Give slow submissions visible acknowledgment. Confirm duplicate protection covers keyboard submission and rapid activation. Restore focus to a usable place after recovery without stealing it from a user who moved on. Preserve previously disabled fields.
- Test accepted-but-pending, partial rejection and ambiguous failure. Acknowledge only what is known. Verify when data may be cleared. Check the existing record before encouraging retries when completion is uncertain.

## Read and state conditions

Intercept the data request in a short Playwright script (`page.route(pattern, handler)`) and drive each case:

| Case | Fulfil with | Watch for |
| --- | --- | --- |
| Empty | `200` with `[]` | First-use guidance, not a blank area or "0 of NaN" |
| Error | `500` | Message and retry, not an endless spinner or a fake empty state |
| Slow | delay before `continue_()` | Loading that matches the final layout |
| Large / long | hundreds of rows, very long names, Arabic mixed with IDs | Overflow, truncation, paging, frozen UI |
| Denied / expired | `401` / `403` | Path forward without losing typed work |
| Stale reply | answer an old request after a newer one | Old results must not replace new ones |

## Proving a fix

Keep the script for each blocker and run it before and after. Add it to the project's test suite when one exists, so the defect cannot return silently.

## What the scripts do not see

The probe reads the page as first loaded. It does not open menus or dialogs, look inside iframes or shadow roots, test more than the first 60 focusable elements, or reach screens behind a click. Pass direct URLs for more routes, use `--state` for signed-in pages, and drive the rest by hand or with Playwright.

For changing lists and multi-record actions, use [record scope](record-scope.md) to reconcile actual IDs. In a partially refreshed view, verify a confirmed outcome is perceivable and focus reaches the next useful control.
