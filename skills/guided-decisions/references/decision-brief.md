# Decision briefs

Use the user's requested format. A compact paragraph is enough if it conveys the decision, its reason, and the next action.

1. **Recommendation.** State the choice and the short answers to other material questions up front. If a missing fact could change the choice, name it and give the likely branches. State the safe step available now, including what can run independently.
2. **Evidence and trade-off.** Cite the strongest source beside the claim it supports. Explain the decisive difference from the strongest realistic alternative. Give comparable units for important numbers. If the user's choice already wins, say so and explain why.
3. **Next action.** Specify what to do, what to verify, and what new result would change the recommendation when relevant. If a blocker requires a user decision, ask one grouped question with concrete options after resolving what you can from the available evidence.
4. **Finish when the user can act.** Deliver the requested wording, answer, or artifact. Confirm only what was actually checked. Keep advice, approval, and execution distinct. Save or update the same decision record when project storage is enabled.

For a hard deadline, give the current safe path, the latest point where alternatives change, and what counts as completion. If a document has stages, confirm the one that actually authorizes the action, such as receipt by the recipient or an agreement already in force. For an ambitious goal, distinguish the buildable part, the limiting requirement, and the test that would justify expanding.

## Optional local structure check

If the user wants a reusable structured brief or the workflow needs an automatic check, use a JSON object like this and run `python3 scripts/check.py brief <brief.json> --project <project-root>` with the actual installed script path. Keep the plain-language answer as the user-facing deliverable when requested.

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

Use `file:<project-relative path>` for workspace evidence and a web URL for web evidence. Use `source:<specific identifier>` for a named record or supplied case document. The checker reports missing fields, structural contradictions, and missing local files. It checks reference format and local file existence. Independently judge source authority, the meaning of evidence, approval authenticity, and the recommendation. If Python 3.9 or later is unavailable, read the fields against this checklist by hand.
