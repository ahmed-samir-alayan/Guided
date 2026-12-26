# Changelog

## 3.0.0 (2026-12-26)

Version 2.0.0 was finished but never published. This entry lists what is new since the published version 1.1.0.

### New for you

- **Thirteen modes.** Type a word after the skill name, such as `rank` or `continue`, or say it in your own words. Each one has a short playbook: what decides it, the trap, the sum, and the shape of the answer.
- **From a folder of files to a page you can present** with `scripts/decide.py`. `start` prints a reading sheet: last safe moments, tax, signatures, binding sentences with their line, and up to 18 questions about the case. The agent writes the page. `check` names what is missing, at most ten lines and three rounds.
- **A search for the best set** under limited days or money, filled from the table in your files. It knows must-dos, dependencies, and things that two items can share, and says what it assumed.
- **Options nobody listed.** The calculator tries mixes of two offers and several sizes. When a better mix waits for one unconfirmed fact, it says which.
- **Approval for the final pick.** It checks the option, the amount, and the high case against the yes on file, and names who is missing. An option that breaks a limit is never put forward without saying so.
- **Seven kinds of sum** in `scripts/compare.py`: compare, rank, stages, test, forecast, rate, and sum. It has scenarios, the smallest worst case, turning points for one and two inputs, and ready facts for the answer.
- **One-page brief** with `scripts/brief.py`: a self-contained page in English or Arabic, light and dark, on one A4 sheet.
- **Draft check** with `scripts/check.py draft`: promises, leaks of your budget or other offers, numbers with no source, tool talk, and length, in English and Arabic.
- **Look back** with `scripts/check.py outcomes`: expected against happened, by confidence. `due` lists saved decisions with a date that has come.
- **Arabic wording guide**, with neutral forms for when the reader’s gender is not known.

### Changed

- **The license is now MIT.** Credit stays in the copyright line. A link back is appreciated and not required, and replies never carry a credit line.
- Yes or no questions have a fixed shape of two to four sentences.
- Replies use the language of the latest message. Drafts for outside parties never accept or promise.
- `SKILL.md` is a short core. Depth is in references that open for one situation at a time.
- Decision records gain optional `Status`, `Review by`, `Tripwire`, and `Outcome` lines. Older records need no change.

### Unchanged

- It starts only when you name it.
- Record folders, and the `brief`, `run`, and `summary` commands. Files that were valid before are still valid.

## 1.1.0 and earlier

- Prepare the initial Guided Decisions package, formerly Reason Call.
- Make the approval condition part of the recommendation when a decision depends on it.
- Honor chat-only and read-only requests when project memory or local evaluation is enabled.
- Provide installation instructions, example prompts, and an optional local checker.
