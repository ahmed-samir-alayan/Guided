# Audit log and scoring

## Log and coverage

Use the project’s preferred artifact location. For a full pass, provide a durable Audit Log with a concise summary and enough detail to replay significant checks. Group repeated successful checks only when the grouping states what was exercised.

| ID | Surface, role and state | Scenario and evidence | Severity / priority | Decision and action | Baseline | After | Adjacent check / limits |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Stable ID | Route, platform, input, theme and relevant data | Steps, expected outcome, actual outcome, screenshot/log/source or test ref | High / Medium / Low with user impact | Keep, Fix, Add, Not applicable or Unverified | Pass / Fail / Unverified / N/A | Pass / Fail / Unverified / N/A | Result or reason unverified |

List high-impact findings first. An observed collapse of a critical task, inaccessible critical flow, wrong durable outcome or lost work is a High finding and may be a release blocker. Medium is significant friction with a workable recovery. Low is a local craft or convenience defect. State user impact, reach, confidence and patch effort separately. Deduplicate issues with the same root cause and note affected consumers. Register separate failure assertions within one issue only when they verify different outcomes.

Report discovered, runtime-exercised, source-inspected and unverified surfaces. Define an explicit coverage denominator. A chart, route, role or mode remains unverified if an environment or test state was unavailable. Medium and low findings do not outweigh a critical blocker.

## Comparable score out of 100

Use scoring for a full audit, or when requested. Choose the applicable acceptance checks within each area before edits. Give the checks stable IDs and comparable weights within the area. Defaults total 100:

| Area | Points |
| --- | ---: |
| Interaction, navigation and task completion | 25 |
| Feedback, state recovery and data correctness | 25 |
| Accessibility and adaptive behavior | 20 |
| Visual craft, design consistency, indicators and motion | 20 |
| Runtime responsiveness and regression verification | 10 |

Set the acceptance criteria before measuring. Mark each check Pass, Fail, Unverified, or Not applicable with reason. Split multipart conditions if partial coverage would be misleading. Divide each area's points over its applicable checks, counting unverified checks as applicable. If an entire area is inapplicable, rescale its points out of the denominator and state it. Each repeated instance of the same common rule can be grouped as one rule with named required consumers. No score should imply each screen was viewed.

Calculate from weighted totals and round only the final display. Let P be passed weight, F failed weight, U unverified weight, and T be P+F+U.

- Coverage = 100 × (P+F)/T.
- Verified grade = 100 × P/(P+F). Show it alongside the measured coverage and unresolved blockers.
- Grade range for the full eligible scope = 100 × P/T through 100 × (P+U)/T. Include the range if U is nonzero.
- If P+F is zero, report insufficient evidence. Avoid comparing grades when the measured checks differ. For before/after, show the paired subset verified in both runs and report newly tested checks separately.

Example with 80 eligible weight after excluding inapplicable checks: P=48, F=12 and U=20 gives 75% coverage, 80/100 verified grade and a possible full-scope range of 60–85. This score summarizes the chosen audit checks. It does not certify usability, security or accessibility.

## Computing it

Do not do the arithmetic by hand. Write one row per check to `checks.csv` with columns `id,area,status` (add `phase` as `before`/`after` to compare) and run `python scripts/score.py checks.csv`. Areas: `interaction`, `feedback`, `accessibility`, `visual`, `runtime`. Status: `pass`, `fail`, `unverified`, `na`. An open blocker is stated next to any grade, however high.

## Comparable evidence contract

For full comparisons use `python scripts/score.py checks.csv --strict --json`. Include a stable scope key for fixture, role, input, variant and acceptance rule. Keep build and log paths in evidence. Use unique IDs per phase. Use a reason as evidence for unverified or inapplicable rows. Define blocker as whether failure of this check would block release. Freeze this property in both phases.

```csv
phase,id,area,status,scope,evidence,blocker
before,save-retry,feedback,fail,editor-v2-keyboard,trace-01-lost-draft,yes
before,back,interaction,pass,editor-v2-keyboard,trace-02-return,no
after,save-retry,feedback,pass,editor-v2-keyboard,trace-03-retry,yes
after,back,interaction,pass,editor-v2-keyboard,trace-04-return,no
```

This two-check demonstration covers only the stated jobs. A full report accounts for all five areas, even when unavailable. Strict mode checks presence, not truth of evidence. Review the underlying traces. Missing rows, altered scopes, newly measured checks and lost coverage appear separately. Compare only paired scores. Keep each original check’s weight even if another check drops out. In both paired results mask all unpaired eligible baseline checks as unverified. Report the resulting paired coverage. Changes in applicability invalidate direct comparison for the affected check. Keep all original checks, even if content is no longer reachable. Score a previously working but now unavailable task as failed when reproduced.

Use `--gate` for a conservative integration check. Exit 1 blocks on lost coverage, missing rows, changed definitions, no measured checks, empty pairs in a comparison, regressions or unresolved critical checks. Persistent unverified nonblockers and existing noncritical failures are warnings. This gate checks regressions and blockers only. Use `--require-complete` to also reject any unverified final check within the declared scope. Neither mode detects undiscovered surfaces or reviews the evidence itself. Exit 2 signals invalid input. A zero exit still requires review of warnings, exclusions and nonblocking failures.

## Handoff

Start with the decision, verified improvements and remaining blockers. Include ranked findings, patches, before/after counts, reruns, new regressions and unverified surface details. When the user wants monitoring, distinguish the actual trial window or observation period from tests in one session.
