# Project evaluation

When the user asks to track use or collect evaluation results in an identifiable project, set local evaluation on in the project settings. Memory and evaluation can each be switched off independently. A chat-only or read-only request overrides local logging for that call. Nothing is transmitted automatically. Store exactly one small JSON object per explicit invocation in `.reasoned-call/evaluation/runs/<invocation_id>.json`, or a private host note using the same fields. Check the storage visibility before logging in a shared repository, and use private host notes for private events. Related follow-ups do not increment the invocation count. Reuse the same event for later completion information. A repeated invocation gets a new ID. Prefer a host invocation ID when available, or a fresh UUID. Use filename-safe IDs. Confirm the file exists before reporting it recorded.

Record a verified UTC timestamp, the skill version (this release: `2026.12.20.2`), and a brief issue code when it would help future review. Record only observed counts, timestamps, and outcomes. Leave an unavailable measurement as null. An open result is still a call. Assign an avoidable follow-up only when the record shows the user had to ask again because information already available was omitted or an unnecessary blocking question was asked. A real missing choice, user pressure, or new evidence is not friction. Active elapsed time takes host measurements and excludes user wait when separately measured. An approval entry needs a user approval event. Verification evidence is a short traceable reference, not a transcript.

```json
{
  "schema_version": 1,
  "invocation_id": "example-2026-12-12-a",
  "invoked_at": "2026-12-12T09:30:00Z",
  "skill_version": "2026.12.20.2",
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

Statuses: `open`, `answered`, `blocked`, `verified`. Memory: `off`, `miss`, `hit`, `refreshed`, `unavailable`. Approval: `not_requested`, `pending`, `approved`. Optional short issue codes describe issues such as `missing_source`, `unclear_term`, or `repeated_research`. Use filenames as IDs, report observations missing on incomplete events, and never treat null as zero. Retain the old event and edit only the matching invocation after confirming the scope.

Use `quick`, `focused`, or `deep` for the depth actually used. When a call changes depth, record the deepest level reached. Count distinct previously reviewed sources reused without a fresh check in `sources_reused`. Count distinct previously reviewed sources actually reopened or reverified for the current question in `sources_rechecked`. If a source was both reused and rechecked, count it only as rechecked. Use `first_usable_ms` only when the host or a review supplies the elapsed time from the request to the first reply judged usable. Keep that elapsed time separate from active work time. These four fields are optional for older records. Use null for unknown values and zero only for observed zero.

For a user-requested review or export, report counts and coverage for each measured field, and summarize recurring friction and outcomes. Keep decision records out of the evaluation export unless explicitly requested. Check whether a proposed change could prevent the issue and verify it on a later independent task before adding it as confirmed local guidance. The user can share the evaluation folder for a later version review. Cross-project aggregation requires the user's explicit request and access to the chosen folders.

When Python 3.9 or later is available, call `python3 scripts/check.py run <event.json>` from the project root after writing the file and `python3 scripts/check.py summary <evaluation/runs>` when reviewing a folder. Use the script path in the installed skill. Pass `--project <project-root>` when running from elsewhere so file references resolve in the right workspace. The summary includes known and missing values per field and flags invalid files separately. For manual checks, verify unique IDs, approval and verification references, and nonnegative measured counts. An avoidable count cannot exceed the total follow-up count.
