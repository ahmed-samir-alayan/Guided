# Coverage ownership and independent review

## Build one map before dispatch

Start with an existing route map or enumerate by navigation, deep links, platform entry points, role gates, overlays and states. Connect routes into tasks. Preserve a short identity record and freeze the test fixture. Distinguish web-at-phone-width from a native app. Partition by shared behavior first, then by platform. Keep one source of truth for decisions and code ownership.

| Example owner | Job and context | Distinct risks | Evidence to return |
| --- | --- | --- | --- |
| Operations | Filter, drill into a record and return | Stale results, lost filters, deep links | Route and selected IDs before and after return |
| Bulk work | Select across pages, export, undo | Wrong scope, permissions, partial completion | Exact expected and observed IDs, counts, receipt |
| Mobile | Resume draft and save with keyboard open | IME occlusion, Back, rotation, offline | Native runtime or explicit emulation label, visible state and persisted result |
| Shared components | Modal, tokens, charts and motion | Fixing one theme breaks another | Consumers, paired states, another route and input |

Use additional agents when available and authorized for independent areas. Split a large dashboard into nonoverlapping journeys. Keep narrow work single-owner. If parallel execution is unavailable, run these passes in sequence and disclose same-author review. Avoid duplicating discovery and waiting on unrelated tasks.

## Brief each owner

Give the request, read/write scope, assigned routes and role, build and fixture, identity constraints, known contracts, available runtime, output location and time or tool budget. Include the concept index, then request only applicable rows. Share no answer keys. A shared component has a single writer. Block writes until the baseline for each affected flow exists.

For every concept family write one row per distinct behavior with IDs, surfaces, applicability, evidence, disposition and next test. Common patterns can share one row only where implementation and behavior match. Example:

| Area / owner | IDs | Applicability | Observation → decision | Retest |
| --- | --- | --- | --- | --- |
| Web inbox | R01 R06 A03 | Async list | Existing rows vanish on refresh error, runtime trace T3 → Fix | Slow refresh, failure, account switch |
| Native editor | R12 R14 R25 | Android draft | No emulator → Unverified | Back cancel, open keyboard, rotate, restore |
| Reports | R20 | No hover submenu | Source and rendered navigation → N/A | Recheck if menu type changes |

## Integrate and challenge

1. Group by user consequence and shared cause. Keep distinct failures separate where a fix can solve one but miss the other. Resolve disagreements by replay on matching fixtures. Keep unresolved evidence explicit.
2. Freeze each risky batch. Give a fresh reviewer the original job, runnable build, fixture, scope and acceptance outcome. Withhold author conclusions until the reviewer records independent observations. Recheck the same version after the last change.
3. A reviewer should actively try one result-preserving variation the author did not run, such as a slower second press, different role, resize mid-dialog or same count with different row IDs. Compare against the baseline to distinguish introduced defects from newly discovered ones.
4. Record dissent, action taken and retest evidence. Stop expanding routine tests when cases are equivalent. Spend extra budget on unverified high-impact branches, disputed claims and unique platform behavior.
