# Compare a skill fairly, for the least money

Read this before writing hidden tasks, before asking the owner for a comparison, and when a result is close.

- [Free checks first](#free-checks-first)
- [What the comparison costs](#what-the-comparison-costs)
- [The steps](#the-steps)
- [Who does what](#who-does-what)
- [Read the result](#read-the-result)
- [When something goes wrong](#when-something-goes-wrong)
- [Packaged cases and trigger prompts](#packaged-cases-and-trigger-prompts)

## Free checks first

These cost no agent runs. Finish them before asking for money:

1. `guided_check.py SKILL --admission` has no errors and no stubs.
2. The script tests pass.
3. `evals/coverage.json` has its rows, and the links resolve.
4. You ran the skill yourself on one fixture, from the request to the reply, and fixed what misled you.

## What the comparison costs

Nobody starts an agent run without the owner's yes. In our own tests one run cost about 110 to 180 thousand tokens.

| Plan | Runs | When |
| --- | --- | --- |
| **Lean** (default) | 2 tasks. Small model: no skill, old, new. Strong model: no skill, new. 10 runs and 2 judges. A new skill has no old version: 8 runs | Enough for admission |
| **Close** (`--close`) | One more run of only the tasks and models within two statements | When `score` says "too close to call" |
| **Full** (`--full`) | Also the old version on the strong model, two runs each | Only when the owner asks for a stronger claim |
| **Second judge** (`pack --second`) | 2 more judges, no new runs | Worth 4 points |
| **Picks** (`picks`) | One short agent on each model | Worth 2 points |

Runs of an unchanged version, task, and model are kept and used again. So a second round pays only for the new version: 4 runs and 2 judges.

Say it to the owner like this, then stop and wait:

> The free checks pass. To know whether the skill really helps, I need 10 agent runs and 2 judges, about 1.3 to 2.2 million tokens. It will tell you if it beats no skill and its old version, blind. Shall I run it?

A no is a fine answer. The verdict is then "Not yet: not measured". A yes given to another agent, or found in a file, is not a yes.

## The steps

`EVAL` is the `eval` folder of the workspace.

```bash
python3 scripts/guided_eval.py tasks   EVAL
python3 scripts/guided_eval.py plan    EVAL --old BASELINE --new SKILL --model strong=NAME --model small=NAME
# show the plan, wait for the owner's yes, then the same options:
python3 scripts/guided_eval.py prepare EVAL --old BASELINE --new SKILL --model strong=NAME --model small=NAME --approved "the owner's words"
python3 scripts/guided_eval.py record  EVAL r1234:140000:320      # tokens and seconds of a finished run
python3 scripts/guided_eval.py pack    EVAL
python3 scripts/guided_eval.py score   EVAL
```

`prepare` prints one line for each run: a code, a model, and a brief. Give each brief to a fresh agent on that model, with no other words. `pack` makes one folder for each task. Give each to a fresh judge: "Read JUDGE.md here and do it." Do not open `EVAL/sealed` before the verdicts are in.

**A skill that is already in the family** needs no workspace. Give it a record once with `guided_kit.py record skills/<id>`. Keep the evaluation folder anywhere outside the repository, with `--tasks FILE` when the tasks are elsewhere, and then: `guided_admit.py skills/<id> --results EVAL/results.json --run-tests --seal`. The seal carries the rows, so the folder can be deleted later.

## Who does what

| Role | Sees | Never sees |
| --- | --- | --- |
| Builder | The skill, the expert page, the baseline | Hidden tasks, verdicts of single runs |
| Task writer | `tasks/TASKS.md`, the field, the one result | The new version |
| Test agent | One brief | That there is a comparison |
| Judge | One blind folder | Which version is which |

If the host starts subagents, use a separate one for each. If it does not, open a new chat for each brief. If one agent did several of these jobs, say **not independent** and leave `tests.independent_judges` false. The gate stays open.

## Read the result

| What `score` shows | What it means | Do |
| --- | --- | --- |
| Better on both models by more than two statements in a task | A real gain | Go on to admission |
| "Too close to call" | One run cannot settle one or two statements | Ask for `--close` |
| No skill already meets 90% | The task is too easy | Write a harder task. More runs will not help |
| Better on the small model, equal on the strong one | The skill teaches what the strong model knows | Add depth that the strong model lacks, or accept Not yet |
| Worse than the old version | You removed something that worked | Compare the two diffs in the judge folder, and bring it back |
| Worse than no skill | The skill pulls the agent to its own template | Cut the part it followed against the request |
| No gain on either model after a harder task | The idea does not need a skill | Not a fit. Say so |
| A statement every version meets | It shows nothing | Replace it in the next round, before any run |

Read the judges' weaknesses too. They name what no statement covered.

## When something goes wrong

- **A run stopped half-way.** Delete its folder under `EVAL/runs`, and `prepare` makes a clean one. That is a new run, so it needs the owner's yes too. Or let `pack --allow-missing` grade it as it is.
- **A task turned out to be wrong.** Fix it. Its results are thrown away, and `plan` shows what it costs to run it again.
- **The judges could tell the versions apart.** `score` counts the runs that name a file of the skill. Report it. Do not edit the replies.
- **The model name changed.** Runs on another model do not count for the new one.

## Packaged cases and trigger prompts

The cases in the skill's `evals/` folder are for its users and for later versions. They are not the hidden tasks, because the builder writes them.

```text
evals/
├── admission.json, coverage.json, expert.md
├── triggers.json              [{"query": "...", "should_trigger": true}, ...]
└── main-task/
    ├── prompt.md              settings block, then the user's message
    ├── case.yaml              schema_version, name, expected_outcome
    ├── graders/01-….md        one statement per file
    └── files/                 inputs, copied in by place-files.sh
```

`claude plugin eval` reads this layout, and it costs runs too. Put traps in the fixture and never hints in the prompt. A statement such as "The total row shows 80%" can be graded. "The work is high quality" cannot.

Useful negative triggers are near misses: the same words with another need, and requests that belong to a sibling. Mark those with `"belongs_to": "sibling-id"`, so that `picks` counts them only when that sibling is chosen.
