# The expert behind this skill

A principal engineer who has started, changed, and rescued business applications for ten years, signs off releases, and gets the call when two screens show different numbers.

"Alone" is what a strong agent does without this skill. It is inferred from earlier blind runs and from experience, except where it says seen.

| # | Situation | What the expert does | Alone | Where it lives |
| --- | --- | --- | --- | --- |
| 1 | A new status, type, or role | Lists every reader of the old values and decides each one | Finds labels and buttons. Misses counts and jobs (seen) | `scripts/impact.py` |
| 2 | A count that subtracts | Checks which group the new value lands in | Misses it (seen) | `scripts/impact.py` |
| 3 | A date field that code reads as a status | Gives the new meaning its own field | Reuses the field (seen) | `scripts/impact.py` |
| 4 | A list that shows 20 rows | Makes row 21 reachable | Misses it (seen) | `scripts/scout.py`, `scripts/probe.py` |
| 5 | A page in two languages | Adds the text in both, with plural forms | English only (seen) | `scripts/finish.py` |
| 6 | Two people act at once | Puts the check inside the write | Check, then write | `references/api-reliability.md` |
| 7 | An old screen meets a changed record | Names the real reason and refreshes | A wrong or general message (seen) | `scripts/walk.py` |
| 8 | A role change | Role by route table, other doors included | Hides the button and tries one route | `scripts/probe.py` |
| 9 | A field that a role must not get | Leaves it out of the answer | Hides it on the screen | `scripts/probe.py` |
| 10 | An export | Same filter, same rights, all pages, safe cells | Exports what the page holds | `references/cases-data.md` |
| 11 | An import | Row report, safe to run twice, encodings | The clean file only | `references/cases-data.md` |
| 12 | A schema change on live data | Five steps, old and new code side by side | One step | `references/data-model.md` |
| 13 | Old rows without the new field | Writes down what empty means | Forgets them | `references/data-model.md` |
| 14 | A bug nobody can explain | Reproduces, halves, one guess at a time, turns it on and off | Repairs the first suspect | `references/fix.md` |
| 15 | Wrong for one person only | Lists what differs and changes one thing | Partly | `references/fix.md` |
| 16 | Old browser storage | Plants the old record and loads it | A clean session (seen in 1.1.0) | `scripts/walk.py` |
| 17 | The same fault in a second place | Searches by the field and the assumption | Repairs one place | `references/fix.md` |
| 18 | Harm already done by the bug | Says how many records and asks | Silent | `references/fix.md` |
| 19 | A new app from one sentence | One path, riskiest part first | Many thin screens | `references/start.md` |
| 20 | "Is it finished?" | Tests the promises, tries to break them | Reads code, runs tests | `references/prove.md` |
| 21 | "Can we release?" | Looks for what stops it and tries the way back | A general list | `references/ship.md` |
| 22 | Another service may not answer | Time limit, unknown state, daily comparison | try and catch | `references/api-reliability.md` |
| 23 | Events that come in | Signature on the raw body, once per ID, any order | Signature only | `references/cases-people-systems.md` |
| 24 | A scheduled job | Lock, catch up, safe twice, clock changes | A plain timer | `references/cases-people-systems.md` |
| 25 | A due day | A calendar day in a named zone | A moment in UTC (seen) | `references/cases-data.md` |
| 26 | Money and stock | Exact numbers, one rounding place, conditional decrease | Mostly right | `references/cases-data.md` |
| 27 | Delete and undo | Finds every reader of live rows | Misses exports and pickers | `references/cases-data.md` |
| 28 | A table on a phone | Measures at 360 and looks | Not measured (seen) | `scripts/walk.py` |
| 29 | A shared style | Finds who uses it first | Changes it for one page (seen) | `scripts/finish.py` |
| 30 | Ideas on the way | Lists them and does not build them | Adds extras (seen) | `scripts/finish.py` |
| 31 | "Just look" | Works on a copy and proves that nothing changed | Leaves pictures behind (seen) | `scripts/finish.py` |
| 32 | An assumption | Writes it as one | Puts it under confirmed rules (seen) | `scripts/finish.py` |
| 33 | A tiny request | Four lines | The same | `SKILL.md` |
| 34 | A model writes text in the app | Draft, source, a person accepts | Partly | `references/cases-people-systems.md` |

## Sources read for version 3.0.0, December 2026

- PostgreSQL manual: ALTER TABLE, CREATE INDEX, transaction isolation
- OWASP: API Security Top 10 (2023), Authorization, File Upload, CSV Injection, Top 10 for LLM applications (2025)
- W3C: WCAG 2.2, and its pages on target size and status messages
- AWS Builders' Library: timeouts, retries, and backoff with jitter
- IETF draft on the Idempotency-Key header, version 09. Stripe on idempotent requests and webhooks
- Microsoft Azure Architecture Center: Saga pattern
- Unicode CLDR: plural rules. IANA time zone data for 2026, read with Python
- web.dev: Web Vitals. Node.js: release list
