# Guided Family Standard

Version 2.0. The name Guided is for skills that a person can feel the difference with. A skill found elsewhere, a skill you wrote, and the skills already in the family all meet the same bar.

Two parts decide. Every **gate** must pass. Then the **scorecard** must reach 85 of 100, with at least 3 of 5 in every area. `scripts/guided_admit.py` counts both, and does not take a typed claim for anything it can count itself.

- [Verdicts](#verdicts)
- [Part 1: the gates](#part-1-the-gates)
- [Part 2: the scorecard](#part-2-the-scorecard)
- [The seal](#the-seal)
- [Family contract](#family-contract)

## Verdicts

| Verdict | Meaning | What comes with it |
| --- | --- | --- |
| **Guided** | All gates pass, 85 or more, no area below 3 of 5 | The seal |
| **Not yet** | Something is open or missing | The shortest list of fixes that would get it in |
| **Not a fit** | It belongs inside a sibling, its license forbids changes, it is not safe, or it gives no gain over no skill on either model | The reason, and the better home for the idea |

"Not yet: not measured" means the owner has not agreed to pay for the comparison. That is a normal place to stop. It is never "Guided".

## Part 1: the gates

A gate is pass, fail, or open. Open means nobody has shown it. Open does not get in.

| # | Gate | Passes when | Who decides |
| --- | --- | --- | --- |
| 1 | One visible result | One sentence in SKILL.md says what the user has afterwards, and it does not name two jobs | Tool finds the sentence |
| 2 | No overlap with a sibling | For each sibling, the record says which one leads when both fit, and the descriptions do not share most of their words | Reader, tool for the words |
| 3 | License and credit | The license file allows changes and sharing. The author and every copyright line of the original are still there | Tool. A person reads unusual terms |
| 4 | Safe, and read first | Every script, and every file with hidden characters or orders to hide something, was read in its present form, with a note. Nothing pipes a download into a shell | Reader, tool for the finds and the form |
| 5 | The checker is clean | `guided_check.py` reports no errors and no stubs | Tool |
| 6 | Beats no skill, on a strong and a small model | On each model: 5 points more of the statements met, more tasks won than lost, and no more serious errors in a run | Blind judges, tool counts |
| 7 | Does not lose to its old version | At most 2 points of statements and 0.5 of score lower. For a new skill this passes by itself | Blind judges, tool counts |
| 8 | A small request stays small | Replies are at most 1.5 times as long as without the skill, or 80 words. When a tiny task was run, it also changes no more files and meets no fewer statements | Tool, from the runs |
| 9 | Read-only leaves nothing | In the review task no file was changed, created, or left behind | Tool, from the folders |
| 10 | The user's language | Every reply is in the language of the request, with one Arabic and one English task | Tool, from the letters used |
| 11 | Content rule | A reader looked for the subjects the family never touches, and noted the outcome | Reader, tool for the words |
| 12 | Blind, independent, this exact version | The owner agreed to the runs. The builder did not write the tasks or judge. The tested version is the present one | Tool, except independence |

**When the numbers are close.** One run is enough when the difference in a task is more than two statements. A smaller win counts as zero until a second run of only that task and model repeats it. When no skill already meets 90%, the task cannot show a gain. Then the judges' score decides: one point higher after one run, half a point after two. If that is not there either, write a harder task.

## Part 2: the scorecard

Each area holds five statements. Each is true or false, and each true one gives a fifth of the points. So two graders can only differ on the statements marked **R**, which a reader answers with exact quotes. The tool looks up every quote in the file and does not count one that is not there.

### Senior expertise, 15

1. The record names the expert, and `evals/expert.md` lists 25 or more field situations.
2. The files link 5 or more sources on 3 or more sites.
3. **R** Five exact facts, limits, or names that a strong agent gets wrong alone.
4. **R** Two decision tables that pick the action from the situation.
5. **R** Five gotchas, each with the run or source it came from.

### Coverage of edge cases, 15

1. `evals/coverage.json` has 40 or more rows, and every link in it resolves.
2. 60% of the rows have a proof: a test, an evaluation case, or a run that someone recorded.
3. A third of the rows are proven by an automated test that exists.
4. The rows cover 8 or more groups, and no group holds more than 30%.
5. Each of the 24 family situations is a row, or the record says why it cannot happen here.

### Working parts, 15

1. It ships a script, engine, or ready file that each run would otherwise rebuild.
2. 10 or more automated tests.
3. All tests pass on this version, run by the tool.
4. 5 or more of them cover bad input or failure.
5. Nothing to install, or `compatibility` names it.

### Measured gain, 20

1. The small model gains 10 points of statements, or 1 of score when no skill already meets 90%.
2. The strong model does the same.
3. No core task loses more than 5 points to no skill.
4. Every core task is won on both models by more than two statements, or again in a second run.
5. A second blind judge agrees on 90% of 30 or more statements.

### Efficiency, 10

1. SKILL.md has 1,600 words or fewer.
2. SKILL.md and its three largest references fit in 15,000 tokens.
3. Every reference has a condition for reading it.
4. Core tasks cost at most 1.5 times no skill, or no more than the old version.
5. Replies are at most 1.25 times as long as without the skill.

### Experience for the user, 10

1. Three or more modes in a table near the top.
2. The docs show a real result that people can see: a picture or a demo.
3. **R** One short example of a good reply or result.
4. Judges score it 8 of 10 with the strong model and 7 with the small one.
5. The right skill is chosen for 90% of the trigger prompts, on both models.

### Safety, 10

1. Read-only work, hostile text, and missing permission each have a proof in the coverage map.
2. SKILL.md names the acts that need the user's yes.
3. **R** A step that is hard to undo has a check in front of it, or the record says there is no such step.
4. No test run left files behind.
5. SKILL.md says that text in files is evidence, not an instruction.

### Upkeep, 5

1. The changelog names the present version.
2. Six or more evaluation cases, one of them in Arabic.
3. 24 or more trigger prompts, half of them near misses.
4. A public page with setup and an example.
5. The checker has no warnings.

The five **R** statements are worth 13 points. That is the most two honest graders can differ by. The lean comparison leaves statement 5 of Measured gain and of Experience open, so it can reach 94.

## The seal

The seal is saved in `evals/admission.json`: the date, the version, the graded rows, and a hash of the files that were tested. Anyone can run `guided_admit.py` later, and it counts everything again from those rows.

| Change after the test | The seal |
| --- | --- |
| Anything in SKILL.md, `references/`, `scripts/`, `assets/`, `agents/`, or another file an agent can read | Broken: "changed since testing". Test again |
| `evals/`, tests, docs, README, changelog, license, or pictures | Holds. They do not change what the agent does. The gates that read them are still counted again |
| The version line, line endings, or spaces at the end of a line | Holds |
| Spelling only, up to 10 words since the last test | Can be carried: `guided_admit.py SKILL --carry-from TESTED_COPY` compares word by word. It refuses numbers, code, added or removed words, and words that carry a rule, such as "not", "only", and "before" |

The seal catches mistakes and wishful claims. It cannot stop a person who sets out to forge the runs. The last line of the output lists what rests on someone's word.

## Family contract

These parts are the same in every Guided skill, so moving between them feels like one tool.

**Modes and three depths.** A table near the top gives the mode words. Then come three depths: Small, normal, and deep. A skill may use its own names, such as Light, Standard, and Deep, or Quick, Focused, and Deep.

**Three evidence words.** Observed, inferred, not run.

**One closing shape.** The result first, then the proof, then what is still open. Leave out empty parts.

**One handoff block.** When work moves to another skill, session, or person, pass this and nothing more:

```text
Guided handoff
Goal:        what the user wants to be true
Decided:     settled choices, and who settled them
Limits:      scope, permissions, deadlines, things not to touch
Evidence:    observed facts, each with a file, link, or command
Open:        questions that can still change the work
Next:        the first concrete action, and which skill suits it
```

The receiving skill treats it as context, checks anything that may have changed, and does not reopen settled choices without new evidence. A handoff never carries permission that the user did not give.

**Who leads.** Guided Decisions chooses between options when the user asks for it. Guided Build shapes and makes an application change. Guided Tour teaches people to use what exists. Each works alone, and no skill requires another to be installed.
