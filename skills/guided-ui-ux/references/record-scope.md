# Record membership and review integrity

Use this for lists, reports, file managers and any operation affecting multiple objects. First choose the smallest applicable branch. Freeze expected results from the fixture or a separate trustworthy query before observing the candidate.

## Read a changing list

- Include more than one page, ties, excluded records, blanks and a final partial page. Enter from a later page. Narrow or broaden a filter, then walk the results through the real Next control. Compare each stable key exactly once. Check order only for the specified sort and tie rule. Reconcile count, summary and exported data where relevant.
- Choose a previously valid offset or cursor that becomes invalid with the narrowed result. Require the next valid contract-defined position (usually the first page unless preserving an anchor is intentional). Separately test a genuinely empty query and Back. Rebase obsolete offsets and cursors on a query change. Preserve still-valid criteria, repeated parameters, sort, and display preferences. A subsequent sort can mask the original fault. Check before sorting.
- Sort or filter while a progressive list displays only its initial subset. Use an expected first match outside the rendered window, then reveal additional records. Verify global sort membership before rendering slices, and keep intentional partial-result scope explicit. Test sorting another column in the truncated list, reversing the existing direction, direct return from detail, and reload. Select a known record which will move outside the next rendered slice; after sorting verify the same selected IDs, visible selection feedback and a way to act on or clear the selection. A correct first row does not prove that selection, scroll or focus survived replacement. Preserve selected identities across windows with explicit selection state and access; if expansion is necessary to preserve actionable selection, check its rendering cost and never expand silently on every ordinary sort.
- Test the list controls at both sides of the actual breakpoint. Start with Tab from a neighboring control, open by keyboard, then resize while a link has focus. Keep focus on a visible operable item or close and restore it to the trigger. Inspect the next Tab and reverse Tab. Retest touch activation and one other column. A visible DOM node can sit outside the viewport.

## Change multiple records

1. **Before edits**, define the intended operation, target IDs, how exclusions work and what must stay untouched. Identify whether “all” means a page, a filtered query at commit time or a frozen selection. Derive that from the real contract. Use a disposable fixture. Keep external actions off.
2. **Review** an individual subset, current page and all matching pages separately. Verify the visible and accessible operation, count, scope and exceptions. Name row, master and action controls. Check the mixed state. Exercise select all → cancel → clear → choose a subset. Cancel sends no mutation. Exit and re-enter. A retained selection must be obvious and intentional.
3. **Challenge the open confirmation** with real pointer and keyboard input. Attempt a background row change, swap one item for another with the same count, change the action or filter, then check the visible question again. Test a data refresh if feasible. Read the actual submitted values. Updating the opener's attributes does not update an already rendered dialog. Never execute a live high-risk action to prove it.
4. **Resolve the mismatch**. Keep the reviewed selection stable, or invalidate the review and require a new decision on change. Make the guard cover identity and operation even when totals match. Respect live-query semantics. If membership can change outside this client, describe the limit of a local guard and flag any server-side need. Preserve ordinary row actions and other dialog consumers.
5. **After confirmation** compare the complete affected set against storage, including excluded controls. Check reload, feedback, position of keyboard focus after partial replacement, the next operation and failure → safe retry. Announce only confirmed results. Do not infer how many succeeded from the requested count. A silent connection loss can mean unknown outcome.
6. **Check the return to work**. An empty selection counter is not a receipt. Use the actual affected count or verified refreshed state, avoiding a fabricated success count. If the focused initiating control was replaced, move focus to an appropriate result or usable next control only when needed. For an interrupted response, retain the selection where safe, explain what remains unknown and offer a way to check before retry. Clear stale notices on the next attempt. Test after a prior success and with zero results left. Complete a narrow attempt through failure and recovery. Compare history restoration with a fresh load after a write. Check actual rows and total separately.
7. Report **clarity**, **target integrity**, **completion** and **recovery** separately. A precise but stale question makes a misleading promise. Treat that as open even if an ordinary submission succeeds. Group related symptoms under one cause for prioritization.

## Optional offline comparator

Run `python scripts/outcome.py input.json` from the skill folder or use `-` for stdin. Supply synthetic stable strings or integers, never private identifiers. The comparator checks supplied observations only. Capture them independently. Never copy expected IDs into observed fields to fill a gap.

For ordinary pagination provide every visited page in order. Use `[[]]` for a genuinely empty result. Unexpected empty pages fail, even when the combined sequence matches. Check exact page sizes independently. Use custom checks for sparse or virtualized pages.

Read example with a defined order

```json
{"mode":"read","expected":[4,8,3],"pages":[[4,8],[3]],"complete":true,"ordered":true}
```

Write example for membership in a destination set, such as pinned items

```json
{"mode":"add","complete":true,"action":"pin","scope":"subset","expected":[2,5],
 "before":[7],"after":[2,5,7],"writes":1,"display_count":2,
 "review":{"action":"pin","scope":"subset","ids":[2,5]},
 "sent":{"action":"pin","scope":"subset","ids":[5,2]}}
```

- Use `remove` to leave a set. Specify exactly the IDs expected to change. Use homogeneous fixtures where every selected record should change. For a cancellation supply only `mode` set to `cancel`, `complete`, `before`, `after` and `writes`.
- Use `display_count` for the count at review. Verify the completion message separately against the actual affected count. Normalize operation and scope labels consistently from the task, accessible confirmation and payload. Resolve query flags against the independent fixture. Capture reviewed IDs when the decision is presented, then submitted IDs at dispatch. If no stable evidence exists, mark unverified. Compare full destination membership before and after, including other records.
- One logical mutation is expected for add or remove. Count observed logical submissions. Check transport retries independently. Use custom assertions for chunking, mixed eligibility, concurrent writes, repeated keys, or partial success.
- Exit 0 means the supplied evidence matches. Exit 1 reports mismatches as counts, including the size of symmetric differences for ID mismatches. Exit 2 means incomplete or invalid input. Even a match cannot establish accessible naming, actual focus, visual clarity or reliable source data.
