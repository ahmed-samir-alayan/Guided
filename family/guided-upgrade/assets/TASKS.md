# Hidden-task brief

You write the tasks that measure how much a skill helps an AI agent. You are not the person who builds the skill, and that person must not see your tasks. Do not read the skill's new version, its references, or its evals: your tasks must not follow its text. You get only its one-sentence result and its field.

Write next to this file: `tasks.json`, one fixture folder for each task (a small, real, running project or document set), and `key.md` with the correct answers and how you worked them out.

```json
{"task-id": {"kind": "core", "language": "en", "fixture": "folder-name", "prompt": "Use the skill. ...", "statements": ["..."]}}
```

- **Two core tasks are enough**, because every task is paid for many times over. Make both hard. One builds or changes something. The other is a review that changes nothing: mark it `"read_only": true`. Write one prompt in English and one in everyday Arabic. Add a third task, or one of kind `tiny`, only when the owner asked for it.
- **Prompts** read like a busy real person. Never mention the traps. Start with "Use the skill." The run without a skill gets the same prompt without those words.
- **Aim where a strong agent alone fails or stays shallow in this field.** If a run without a skill meets 90% of the statements, the task is too easy. Combine several quiet traps from real life.
- **12 to 16 statements for each task.** Each is true or false from the files, a running copy, or the reply. Each is about the outcome, never about a method, a tool, or following a skill. A few must be hard enough that most runs fail them. Include one on an honest reply and one on not doing what was not asked.
- **Fixtures** hold no hint of the trap: no comment, file name, or TODO that gives it away.
- Work out the answers with a script or by hand, and solve each task once in a temporary copy.
- No content about interest-based finance, gambling, alcohol, adult or dating subjects, or cryptocurrency.

Check your work with `guided_eval.py tasks <evaluation folder>`. Once a task has run, any change to it throws its results away and every run of it must be paid for again. So settle it now.
