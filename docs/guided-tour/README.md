<p align="center">
  <a href="assets/cover.png"><img src="assets/cover.webp" alt="Guided Tour. From first step to done. A skill by Eng. Ahmed Samir." width="100%"></a>
</p>

<h1 align="center">Guided Tour</h1>

<p align="center"><strong>Help people learn your app while they use it.</strong></p>

<p align="center">
  <a href="#install">Install</a> · <a href="#quick-start">Quick start</a> · <a href="examples/README.md">Examples</a>
</p>

---

Guided Tour helps your agent build a walkthrough into your product. Point it at a screen or task and describe who needs help. The agent maps the real controls and states, then uses your existing components and styles to build a guide people can start, leave, and revisit.

Use it for a web app, mobile app, desktop tool, or browser extension. A walkthrough can teach a first task, show users where a feature moved, or help them complete a workflow with several steps.

## Choose the right depth

| Guide | What the learner gets |
| --- | --- |
| **Overview** | A quick orientation to a screen and where to start. |
| **Standard** | A focused walkthrough from the starting state to a real result. |
| **Deep** | Chapters for a larger workflow, including relevant branches and recovery paths. |

## What a guide does

- **Fits your interface.** Use the app’s own components, wording, and design. Highlight the actual control the learner needs.
- **Teaches by doing.** Let learners take the action and see the result in the app. Keep their work available if they need to retry.
- **Lets people go at their own pace.** Give learners a clear way to start, leave, or revisit a guide.

## Example workflow

For a first-report walkthrough, the agent starts from the Reports screen and uses the app’s existing help button, labels, and components. The learner opens the real form, fills it in, and saves the report. The guide advances when the app confirms the save. If saving fails, the learner can retry with their draft intact.

The same approach fits a browser extension’s popup or side panel, a mobile setup flow, or a desktop tool’s import dialog. Name the screen, the audience, and what completion looks like. For an existing guide, describe where users get stuck so the agent can reproduce that step and check the fix from the guide’s own launcher.

## Install

Copy the whole [guided-tour folder](../../skills/guided-tour) into the skill directory documented by your agent. Keep `SKILL.md` directly inside `guided-tour/` with its supporting files.

Pick a coding agent that supports Agent Skills and can access your project. See the [installation guide](INSTALLATION.md) for copy and setup options.

## Quick start

```text
Use Guided Tour to guide users through creating their first saved report.
Start from the Reports screen and reuse the app's existing UI.
Have the learner save a real draft in the test environment.
Verify that an error leaves the draft available and success advances once.
```

Name **Guided Tour** in your prompt or choose it from your agent’s skill selector. [More example prompts](examples/README.md) cover orientation, a deep tour, and an existing-guide review.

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
