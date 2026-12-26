---
tags: [guided-tour]
max_turns: 40
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Our driver.js tour says "your notes were sent" even when the upload failed. Fix that step so it only moves on when the upload really went through. The upload code is in src/upload.js.

Input files: package.json, src/tour.js, src/upload.js, src/i18n.js, src/en.json
