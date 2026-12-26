# Project memory

Read this when the user asks to save, recall, or revisit a decision, or when the project already has `.reasoned-call/project.md`.

## May I write?

| Situation | Do |
| --- | --- |
| Chat only or read only | Write nothing, even when memory is on. The setting itself stays as it is |
| The user asks to save this decision | Write that one record |
| The user asks to remember across chats | Create `.reasoned-call/project.md` with memory on, then keep records |
| The profile says memory is on | Update the matching record when this skill is used |
| The user only gave access to a folder, or shared a record to read | Write nothing |
| The repository may be shared and the decision is private | Ask for a private place, or keep it in chat |
| The user says stop | Stop reading and writing, set memory off, delete nothing |

Use the project's own private notes, or else `.reasoned-call/decisions/<task>.md`. Keep updating an older `.evidence-first/<task>.md` where it is. Never write in the installed skill folder, in other projects, or in account-wide memory, and never commit or publish a record. Leave out secrets, needless personal details, and raw chat. If a read or write fails, say so, and give the handoff in chat.

## Recall

1. Open the record the user names. Otherwise search both folders by task name, version, or keyword, and open only the likely match. If two still fit, ask which.
2. For "what did we decide?", answer from the record: what was approved, on what evidence, under which conditions. Do not research again.
3. Reopen only what a new version, scope, date, or fact affects, or what the user asks to refresh. Say what changed.
4. A record is history, not a new permission. If new evidence breaks it, mark it as needing review and keep the old approval visible. Record a new approval only after the user gives it.

## One small record for each decision

```markdown
# <Task>
Status: open
Scope: <project, goal, hard requirements, versions>

## Decision
- <Choice>: <recommended, or approved by whom and when>. <Strongest evidence>. Flips if <fact and threshold>.
- Expected: <the result in numbers, by when>. Confidence: <high, medium, or low>, because <reason>.

## Evidence
- <Source, exact place, date>: <what it supports, and its limit>. <observed or inferred>

## Watch
- Review by: 2027-02-01
- Tripwire: <signal> | <threshold> | <who watches> | <what we do> | 2027-01-05

## Changes
- <Date>: <old call> to <new call>, because <new fact>.

## Result
- Outcome: <date> | <expected> | <happened> | <held, partly, or broke> | <confidence>

## Open
- <Missing fact, who has it, next check>
```

Leave out `## Result` until something happened. Read the latest copy first, keep other people's edits, and check the write. Set `Status: closed` or `Status: superseded by <file>` when it no longer applies.

`python3 scripts/check.py due <folder> [--within 14]` lists open records with a review or tripwire date that has come, and watch lines it cannot read. It only reads dates: check the signal, then act or move the date.

## Look back: expected against happened

When the user says how a decision turned out, or a review date has come:

1. Read what was expected in the record, before you hear the result again. If nothing was written, say so. Do not invent what "we expected".
2. Judge two things apart: **the call** (was it right with what was known then?) and **the result** (what happened). A good call can end badly, and a lucky one can end well.
3. Find the input that was off, and by how much. That number corrects the next forecast.
4. Say what to do now: keep, change, or stop. Then one rule to keep, only if it would have changed this call.
5. When memory is on, or the user asks to save it, add one line under `## Changes` and one under `## Result`:

   ```text
   - Outcome: <YYYY-MM-DD> | <expected> | <happened> | <held, partly, or broke> | <high, medium, or low>
   ```

`python3 scripts/check.py outcomes <folder>` lists these lines, the gap in percent, how often each confidence word held, and records whose review date passed with no outcome. Under 10 outcomes it says that there are too few to judge.

## The project profile

`.reasoned-call/project.md` holds the scope and settings (memory on or off, evaluation on or off), confirmed facts with source and date, confirmed preferences and when they apply, checks that prevented a repeat mistake, open items that matter, and links to records. A user's correction goes in with its scope. Guesses and one-off exceptions stay out.

## Usage events, only when the user turns evaluation on

Write one JSON file for each explicit use, named by its ID, in `.reasoned-call/evaluation/runs/`. Update that same file on follow-ups. Nothing is sent anywhere.

```json
{
  "schema_version": 1,
  "invocation_id": "example-2026-12-12-a",
  "invoked_at": "2026-12-12T09:30:00Z",
  "skill_version": "3.0.0",
  "status": "open",
  "memory": "hit",
  "followups": null,
  "avoidable_followups": null,
  "elapsed_ms": null,
  "tokens": null,
  "check_depth": "focused",
  "sources_reused": null,
  "sources_rechecked": null,
  "first_usable_ms": null,
  "approval": "not_requested",
  "approval_ref": null,
  "verification_ref": null,
  "issue": null
}
```

- `skill_version` is `metadata.version` from SKILL.md. Leave older values in older files.
- `status`: open, answered, blocked, verified. `memory`: off, miss, hit, refreshed, unavailable. `check_depth`: quick, focused, deep, using the deepest level reached. `approval`: not_requested, pending, approved.
- Record only what was measured. Unknown is `null`, never 0. A source that was both reused and rechecked counts only as rechecked. `elapsed_ms` leaves out time spent waiting for the user. `first_usable_ms` runs from the request to the first usable reply.
- A follow-up is avoidable only when the answer left out something it already had, or asked a question it did not need. New facts and pressure do not count.
- `issue` is a short code such as `missing_source` or `unclear_term`.

Check one event with `python3 scripts/check.py run <event.json> --project <root>`, and a folder with `summary <folder>`. Report known and missing counts for each number. Combine projects only when asked.

## A brief that a tool can check

Only when the user or a workflow wants the decision as JSON. For a page that people read, see `scripts/brief.py`.

```json
{
  "recommendation": "Use option A for the pilot.",
  "decisive_reason": "It stays under the 1% decline limit.",
  "next_action": "Repeat the same trial before full rollout.",
  "status": "advice",
  "evidence": [{"claim": "Option A declined 40 of 5,000 valid cards.", "ref": "source:checkout-trial-2"}],
  "approval": "pending",
  "approval_ref": null,
  "verification_ref": null
}
```

`status`: advice, blocked, verified. `approval`: not_requested, pending, approved. `ref`: a web URL, `file:<project-relative path>`, or `source:<name of a record>`. Run `python3 scripts/check.py brief <brief.json> --project <project root>`. It checks structure and local files. It cannot judge whether the evidence is right or the approval is real.
