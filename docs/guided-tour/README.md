<p align="center">
  <a href="assets/cover.png"><img src="assets/cover.webp" alt="Guided Tour. From first step to done. A skill by Eng. Ahmed Samir." width="100%"></a>
</p>

<h1 align="center">Guided Tour</h1>

<p align="center"><strong>Help people learn your app while they use it.</strong></p>

<p align="center">
  <a href="#install">Install</a> · <a href="#quick-start">Quick start</a> · <a href="examples/README.md">Examples</a>
</p>

---

Your agent builds help into your product: a tour, a single hint, a setup checklist, or a short what's new. People start it themselves, do the real task, and the guide follows what they do. Then the agent walks it in a real browser before it says "done".

<p align="center">
  <img src="assets/demo.webp" alt="The demo app. A guide leads from the Record a sample button to the pH field, then to Save reading, then to the new row in the table. The language switches to Arabic while the guide is open, and everything mirrors." width="100%">
</p>

Say it the way you would say it to a colleague:

```text
/guided-tour  Show new volunteers how to save their first reading. They use phones.
```

## What people notice

| Usual tours | A guide from this skill |
| --- | --- |
| A card floats over a dimmed page | For a task, a quiet strip in the page beside the thing itself. It covers nothing, and it moves into the drawer with you |
| Points at the first row, whatever you do | Follows the item you took, to its new place. Undo leads back |
| One big box over the whole form | The highlight goes to the field in use, then to the button |
| The card covers what it talks about | The card stays off the fields, open menus, calendars, and every control its text names |
| Next, next, next, "Well done!" | It moves on when your app confirms the result. Fast people are followed, a Cancel leads back |
| "Your report is saved" after Skip | It says so only when it is true |
| Jumps from place to place | It glides between steps and fades when the person prefers reduced motion |
| Breaks in Arabic | Mirrors, and switches language while it is open |

## Ask for what you need

| Word | You get |
| --- | --- |
| `build` | A tour or hint that works with your real controls |
| `plan` | The stops and decisions in chat, no files |
| `audit` | What is wrong with an existing tour, worst first. Nothing changes |
| `fix` | The fault reproduced, then repaired |
| `polish` | Look, motion, and a light touch of haptics |
| `checklist` | First steps that tick from your app's real state |
| `whatsnew` | A dot on a button and a short list behind it |
| `measure` | Which step to cut, and whether people learned the task |

You can also just describe it, in any language. If a tour is the wrong answer, for example when the screen needs a better empty state, the agent says so first.

## How it works

1. **One command reads your page** at desktop and phone size. It finds the exact labels, hidden panels, look-alike buttons, risky actions, and your colors. It copies the engine that fits and writes a draft. It also lists the questions your app raises, such as who may do a step, or who receives what a learner sends.
2. **The agent answers them and writes the words.**
3. **One command proves it.** It refuses while a question is open. Then it walks the guide at three sizes with real input, skips, starts again, acts early, cancels, fails a save, and answers one late. Each finding says its fix.

## What ships with it

| Part | What it is |
| --- | --- |
| **Tour engine** | No dependencies. One file of 50 KB (18 KB compressed) for small apps, or modules with types. Used only when your app has no tour library |
| **Extras** | Hint with a dot, help after a repeated mistake, checklist, what's new. With rules that keep them from nagging |
| **Scripts** | `guide.py` for the two commands above. Under it a page survey, auditors for tours and for checklists, and an anchor check. They also read driver.js and React Joyride tours |
| **Native templates** | SwiftUI and Flutter, each tested. Guidance for Compose and React Native |
| **References** | 66 kinds of interface element, each with what to highlight, what "done" means, and what goes wrong |

Try the [interactive demo](https://ahmed-samir-alayan.github.io/Guided/docs/guided-tour/demo/), a small bilingual app with switches that try to break the guide. To run it locally, start `python3 -m http.server` from the repository root and open `http://localhost:8000/docs/guided-tour/demo/`.

[What was tested, and what was not](VALIDATION.md).

## Install

Copy the whole [guided-tour folder](../../skills/guided-tour) into the skill directory documented by your agent. For Claude Code, that is `~/.claude/skills/guided-tour/`, or `.claude/skills/guided-tour/` inside one project. Keep `SKILL.md` directly inside `guided-tour/` with its supporting files.

Pick a coding agent that supports Agent Skills and can access your project. See the [installation guide](INSTALLATION.md) for copy and setup options. **If you still have the old `guided-ui` folder, remove it.**

## Quick start

```text
Use Guided Tour to lead people through saving their first report.
Start it from the Help button on the Reports screen.
```

The screen and the task are enough. [More example prompts](examples/README.md) cover a hint, a checklist, a review, a native app, and Arabic.

## Guided family

[Browse the full skill collection](../../README.md).

Guided is a family of reusable guidelines for AI agents. Each skill teaches the agent what to inspect, how to handle the task, and how to check its result.

- [Guided Build](../guided-build/README.md) — Evaluate and verify application changes.
- **Guided Tour** — Build walkthroughs that help people use a product.
- [Guided Decisions](../guided-decisions/README.md) — Compare options and make evidence-backed recommendations.

## Author and license

Made by **Eng. Ahmed Samir** · [@ahmed-samir-alayan](https://github.com/ahmed-samir-alayan).

Licensed under the [MIT License](../../skills/guided-tour/LICENSE).

If it improves your workflow, a GitHub star helps others discover it.
