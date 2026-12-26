<p align="center">
  <img src="https://raw.githubusercontent.com/ahmed-samir-alayan/Guided/main/docs/assets/hero.webp" alt="Ivory Guided lettering over an oil-painted sunset with drifting clouds and rolling waves." width="100%">
</p>

# Guided

**Less guesswork for people and AI.**

Guided is a family of skills for clearer work with AI agents and clearer experiences for the people using what they build. Each skill gives the agent a focused workflow, practical tools, and a way to check what worked.

| Skill | It works like | You say | You get |
| --- | --- | --- | --- |
| [**Guided Build**](docs/guided-build/README.md) | A principal engineer | "Let staff cancel their own request" | The change in every place it reaches, tried as each person, on a phone, and with two people at once |
| [**Guided Tour**](docs/guided-tour/README.md) | A senior product designer | "Show new volunteers how to save a reading" | Help inside the app that glides, follows what people really do, and works right to left |
| [**Guided Decisions**](docs/guided-decisions/README.md) | A senior decision analyst | "Use guided decisions. Which offer?" | One call, exact sums, the number that would change it, and whose yes it needs |

<p align="center">
  <a href="https://ahmed-samir-alayan.github.io/Guided/docs/guided-tour/demo/"><img src="docs/guided-tour/assets/demo.webp" alt="A guide leads a learner from a button to a field, to Save, and to the new row. The language switches to Arabic while the guide is open, and everything mirrors." width="100%"></a>
</p>

[Try the interactive Guided Tour demo](https://ahmed-samir-alayan.github.io/Guided/docs/guided-tour/demo/)

## Get started

**Claude Code.** Type these two lines in the message box:

```text
/plugin marketplace add ahmed-samir-alayan/Guided
/plugin install guided@guided
```

**Codex, Copilot CLI, Cursor, and other agents.** [Download the skills ZIP](https://github.com/ahmed-samir-alayan/Guided/releases/latest/download/guided-skills.zip), unzip it, and copy the folder you want into your agent's skills folder. Setup pages: [Build](docs/guided-build/INSTALLATION.md), [Tour](docs/guided-tour/INSTALLATION.md), [Decisions](docs/guided-decisions/INSTALLATION.md).

Then ask in your own words, in any language. Guided Decisions starts only when you name it.

## Why the results differ

- **One command opens the work, one closes it.** The first reads your project and turns it into questions about *your* app or *your* files. The last refuses while a question has no answer. The agent runs both.
- **Working parts, not advice.** A tour engine, a page survey, a place-by-place impact check, a two-people-at-once test, and a decision calculator. Each has its own tests.
- **Edge cases are written down.** Every skill keeps a map of the situations it handles, and says which ones are proven and which are not.
- **Small stays small.** A one-line change gets a one-line answer.
- **Honest by habit.** Every result is marked **observed**, **inferred**, or **not run**.

## Earlier blind comparisons

Hard, hidden tasks. Judges who did not know which result was which. Statements met, small model and strong model:

| | No skill | With the skill |
| --- | --- | --- |
| **Guided Decisions** | 33 of 64 · 24 of 32 | **43 of 64 · 28 of 32** |
| **Guided Build** | 19 of 32 · 29 of 32 | **22 of 32 · 30 of 32** |
| **Guided Tour** | 17 of 32 · 27 of 32 | 18 of 32 · 26 of 32 for an earlier form. No gain shown yet, and the rebuilt form is not measured |

These were small comparisons on macOS and one agent host. See the [3.0.0 validation record](docs/VALIDATION.md) for checks run on this release.

## Not every skill gets in

New skills enter the family after they pass [twelve gates and score 85 of 100](family/guided-upgrade/references/standard.md), including a blind comparison against an agent working without the skill. The three founding skills ship with their available evidence. Their formal admission seals are pending. Have a skill you want to raise to that level? Put it in `inbox/` and say one sentence:

```text
Read GUIDED.md and bring inbox/my-skill into the family.
```

[GUIDED.md](GUIDED.md) explains what happens next.

## License and credit

The skills and tools are MIT-licensed. See the [artwork notices](docs/assets/TYPE-NOTICES.md) for third-party credits. Use it, change it, ship it in your product. Made by **Eng. Ahmed Samir** · [@ahmed-samir-alayan](https://github.com/ahmed-samir-alayan). A link back is appreciated and never required.

If it improves your workflow, a GitHub star helps others discover it.
