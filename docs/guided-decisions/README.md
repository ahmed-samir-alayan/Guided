<p align="center">
  <a href="assets/cover.png"><img src="assets/cover.webp" alt="Guided Decisions. Evidence before the call. A skill by Eng. Ahmed Samir." width="100%"></a>
</p>

<h1 align="center">Guided Decisions</h1>

<p align="center"><strong>Make a decision you can explain and act on.</strong></p>

<p align="center">
  <a href="#install">Install</a> · <a href="#quick-start">Quick start</a> · <a href="examples/README.md">Examples</a>
</p>

---

Guided Decisions gives your agent guidelines for comparing options, checking a claim, or deciding what to do next. Tell it what you want to achieve, which requirements matter, and what you already know. It can make a recommendation, explain the evidence behind it, and say what would change the answer.

## When to use it

- **Choose between options.** Compare implementation approaches, rollout plans, schedules, or offers against the same requirements.
- **Check a claim.** Check whether a benchmark, report, or source supports the claim under the conditions that matter.
- **Revisit a decision.** Bring back an earlier decision when a test result, deadline, or requirement changes. The skill identifies what the earlier approval covered and what needs a fresh decision.

## What you get

- Compare options against the same requirements and show the evidence that decides between them.
- Get a recommendation with its next step, including any approval or fact needed before acting.
- Revisit the same decision when a price, deadline, or assumption changes. Keep a project record when you choose to save one.

Routine questions get a short answer. Consequential choices can get a closer comparison with the trade-off and the condition that would change the recommendation.

## Example decision

You are deciding whether a new search implementation is ready to roll out. One test measured all queries, including cold starts. Another measured only successful queries after the cache warmed up. The agent flags the difference, recommends holding the rollout decision, and identifies the comparison that could settle it. Run both versions against the same queries and cache conditions, then check speed and error rates against the release criteria.

Give the agent the decision, your hard requirements, and any quotes, records, or measurements it can check. You can ask for a one-line answer, a comparison, or a decision brief. If you want to resume the decision later, you can opt into project notes.

## Install

Copy the whole [guided-decisions folder](../../skills/guided-decisions) into your agent’s skill directory. Keep `SKILL.md`, its supporting files, the license, and the notice together. Follow the [installation guide](INSTALLATION.md) for setup and updates.

## Quick start

```text
Use Guided Decisions to compare the two options below.
My goal is [outcome]. The hard requirements are [limits or conditions].
Use [evidence] and explain which option you recommend, what would change
your recommendation, and what I can do next. Keep the answer in this chat.
```

Invoke the skill explicitly by name. In Codex, use `$guided-decisions`. [More example prompts](examples/README.md) cover changed terms and evidence that cannot yet support a claim.

## Guided family

[Browse the full skill collection](../../README.md).

Guided is a family of reusable guidelines for AI agents. Each skill teaches the agent what to inspect, how to handle the task, and how to check its result.

- [Guided Build](../guided-build/README.md) — Evaluate and verify application changes.
- [Guided Tour](../guided-tour/README.md) — Build walkthroughs that help people use a product.
- **Guided Decisions** — Compare options and make evidence-backed recommendations.

## Author and license

Made by **Eng. Ahmed Samir** · [@ahmed-samir-alayan](https://github.com/ahmed-samir-alayan).

Distributed under the [Reason Call Attribution License 1.0](../../skills/guided-decisions/LICENSE). Guided Decisions was formerly Reason Call. See [NOTICE](../../skills/guided-decisions/NOTICE) for the credit to retain with copies and product integrations.

If it improves your workflow, a GitHub star helps others discover it.
