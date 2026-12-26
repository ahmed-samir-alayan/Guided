---
tags: [guided-decisions]
max_turns: 10
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Use guided decisions. The team wants to move our nightly export from the built-in scheduler to a managed queue service for 60 USD a month, because a queue is more modern. Facts: the export takes 4 minutes, it has a 2 hour window, it failed once in the last 180 nights, the next morning's retry fixed it, and nobody opens the file before 9am. Should we do it?
