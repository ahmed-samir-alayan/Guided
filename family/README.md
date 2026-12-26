# What it takes to be Guided

The name is for skills that a person can feel the difference with. This folder holds the bar, the tools that measure it, and the skill that brings others up to it.

**Have a skill or an idea?** Put it in `inbox/` and tell your agent: "Read [GUIDED.md](../GUIDED.md) and bring inbox/`<name>` into the family." That page is all you need. This one is for people who want to see how it works.

## What a new skill gets on its first day

`guided_kit.py adopt` copies the original, keeps every line of its author, and adds what the whole family has:

| Added | So that |
| --- | --- |
| A table of modes and three depths | People see what they can ask for, and small requests stay small |
| 24 situations every skill meets: a tiny request, Arabic, hostile text in a file, a failure half-way, and more | Nobody starts from an empty list of edge cases |
| Six evaluation cases and 24 trigger prompts, half of them near misses | It can be tested, and it is chosen at the right time |
| Tests that run every script on missing and broken files | A crash is found on day one |
| A page for its expert, and one for its hidden tasks | The knowledge comes first, and the test is not written by the builder |
| An admission record with everything a script can count already counted | You always know what is left |

What only a person can write stays as a `<fill: …>` stub. The checker refuses a skill that still holds one.

## The parts

| File | What it is for |
| --- | --- |
| [standard.md](guided-upgrade/references/standard.md) | The bar: twelve gates, a scorecard of 100, the verdicts, and the seal |
| [rules.md](guided-upgrade/references/rules.md) | Nineteen rules for writing the text, with the studies behind them |
| [expert.md](guided-upgrade/references/expert.md) | How to find what the best senior knows, and what to build from it |
| [evaluation.md](guided-upgrade/references/evaluation.md) | How to compare fairly for the least money |
| [guided-upgrade](guided-upgrade/SKILL.md) | The skill that does all of this with you |

| Tool | One line |
| --- | --- |
| `guided_kit.py` | Makes the workspace, says the next step, puts an admitted skill in place |
| `guided_check.py` | Checks the structure. `coverage --md` prints the edge cases as a table |
| `guided_eval.py` | Plans the cost, prepares clean runs, hides the versions, adds up the verdicts |
| `guided_card.py` | Prints the forty statements of the scorecard |
| `guided_admit.py` | Gives the verdict and the seal |

They need Python 3.9 or later and nothing else, use no network, and start no agents.

## Try it on a skill you have

```sh
python3 family/guided-upgrade/scripts/guided_admit.py path/to/my-skill
```

It changes nothing. It prints the verdict, and the shortest list of fixes.

## Install the skill

Claude Code, in the message box:

```text
/plugin marketplace add ahmed-samir-alayan/Guided
/plugin install guided-upgrade@guided
```

Other agents: copy `family/guided-upgrade` into your agent's skill folder.

## Honest limits

- The seal catches mistakes and wishful claims. It cannot stop a person who sets out to forge the runs.
- Guided Upgrade meets its own bar only in part: it has not been measured against no skill yet, so it carries no seal.

Made by **Eng. Ahmed Samir**.

## Changes

**2.0.0** adds the admission bar, the workspace, the blind harness with its cost plan, the seal, and the coverage map. Version 1.0.0 was a checklist with a checker, and was never published.
