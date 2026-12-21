# Decision record

## Choose the storage scope

- **Current chat or session.** Use the existing conversation or a reliable session note if the host provides one. Offer a compact handoff summary at a material checkpoint if it helps the user resume elsewhere. Report a chat-only record as chat-only.
- **Named project or workspace.** Use the note or file the user names. Keep a durable record when the user asks to save or update it, or has enabled project memory for this scope. A supplied record can be read as evidence. Writing it requires a save request or applicable standing permission. A path supplied for ordinary task work alone leaves the record in the chat. Use the host's private project notes when available. A dot directory inside a repository may be tracked or shared. Keep private decisions in a designated private location or in chat if repository access is uncertain. On a filesystem, default to `.reasoned-call/decisions/<task-slug>.md` in that workspace. Continue updating an existing matching `.evidence-first/<task-slug>.md` in place. Reuse a matching task record and keep unrelated projects and decisions apart. When project visibility or the destination is unclear, keep the record in the chat and ask only if durable storage matters to the request.
- Treat the installed skill directory as read-only configuration. Keep task records in the user's task scope. Use only relevant information and omit credentials, unnecessary personal details, and unrelated chat content. Do not create commits, publish records, or change account-wide memory as part of storing a record.
- If the selected project record is unavailable, say whether reading or writing failed and keep a compact handoff in the current chat. The next session can reuse a supplied handoff. A chat summary may be lost when the host shortens older context or starts a new session.

## Find the right record first

1. Use an explicit record link or the current conversation if it already answers the question. Otherwise, when the project is identifiable and accessible, look for the task in its decision notes. On a filesystem, check the project’s `.reasoned-call/decisions/` and older `.evidence-first/` folders using task names, versions, or keywords. Read only the likely match and check its goal and constraints. If multiple records still plausibly match, ask which decision the user means. If no record is accessible, say what you can reconstruct from available evidence.
2. For a recall-only answer, cite the matching record and state what was approved, what supported it, and any material conditions. Use its evidence summary as the starting point for related work. Reopen underlying sources or search the web only when the user asks for verification or a specific gap, change, or freshness concern affects the requested answer.
3. Keep the recorded approval as history. When new evidence or changed criteria point to a different choice, explain the trigger and mark the previous decision as needing review. Keep the new recommendation distinct from approval. Update the same record in the already chosen project location and verify the write.

## Maintain one small record

```markdown
# <Task>
Scope: <project, goal, key constraints and versions>

## Current answers and decisions
- <Question or decision> — <supported, provisional, or user-approved outcome>. <Strongest evidence>.
- <Only other material findings worth recalling>.

## Evidence
- <Source name, link or exact file location, date/version if relevant> — <what it supports, limits>.
- <Calculation or verification> — <method or check and observed result>.

## Changes
- <Date or point in the task> — <previous judgment → new judgment>. <New evidence or changed constraint and why it matters>.

## Open questions
- <Missing information that could still change the outcome and the next check>.
```

Include only necessary sections and preserve meaningful changes. Keep supporting detail near its source or link to a separate user-approved research artifact if it is long. Read the latest version before updating it. Preserve concurrent edits or surface conflicting changes. Use the latest supported entry as the current answer and keep its earlier state in **Changes**. If evidence invalidates an approved decision, mark it as needing review and explain why. Record a new approved decision only after the user makes it. Note the scope, date or version, and refresh condition for evidence that can expire.
