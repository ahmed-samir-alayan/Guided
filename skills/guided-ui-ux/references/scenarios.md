# Select one counterexample per important failure risk

Use a deterministic fixture with known IDs, ordering and outcomes. First prove normal behavior. Then change one condition at a time. A screenshot is useful for presentation, a recorded event or state transition proves behavior, and stored data or the actual file proves the durable outcome.

| Trigger | Perturbation | Required invariant and suitable evidence |
| --- | --- | --- |
| Dependent form fields | Change the parent after choosing a child, then retry a rejected submission | No stale child ID. Compare sent values with visible selections and returned record |
| Slow save | Type draft B while A is pending. Resolve A late, then retry B | Preserve B or prevent editing clearly. No silent reset of work. Confirm which revision was stored |
| Lost confirmation | Record commits, response is interrupted. Reopen and retry the same intent | Reconcile before retry. Count effects in the fixture. Distinguish duplicate requests from duplicate records |
| Queued or partial success | Return queued state, per-row errors or a business rejection in a successful HTTP response | Show actual state, affected rows and safe recovery. Use the documented response schema |
| Filter or search | Return results for “red” after “blue”. Try Back and refresh | Latest intent controls rows, total, selected IDs, URL and export. Check stale loading indicators |
| Large selection | Select across two pages. Change filter to a different set with identical count | Show exact scope and exceptions before action. Verify exported or changed IDs and untouched controls |
| Role or workspace switch | Switch with cached data, open modal or pending request | Stale content cannot reappear in the new context. Use two isolated fixture roles |
| Offline resume | Reconnect with an edited local draft and a changed server copy | Conflict handled without silent overwrite. Confirm last saved value after reload |
| Mixed direction | Arabic text, signed amount, English identifier, long extension, copied phone number | Compare rendered order, copied string, label association and keyboard sequence |
| Time and currency | Midnight across zones, end of month, negative amount, zero, missing data and very large values | Correct period and units across summary, detail and export. Unknown stays distinct from zero |
| Interruptible motion | Reverse direction during transition, scroll, then toggle reduced motion | Final state reflects last input. Focus and hit targets track visible controls |
| Native lifecycle | Background while dirty, rotate, resume after permission change or system kill | No hidden loss or cross-account restore. Test OS keyboard, safe areas and Back on actual supported runtime |
| Desktop | Move window between display scales, use menu shortcut while typing, reopen a file | Consistent focus, no clipped command or accidental action. Respect OS and editor shortcuts |
| AI-generated output | Stop mid-stream, retry, change context before completion | No duplicated output, orphaned spinner, stale insertion or fabricated completion. Clearly separate generated suggestions from applied changes |

For data-sensitive actions, ask which source is authoritative only when code, product copy and existing tests cannot settle it. Continue unrelated fixes. Never invent an API or make irreversible product choices to make the demonstration look complete.
