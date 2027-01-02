<p align="center">
  <a href="assets/cover.png"><img src="assets/cover.webp" alt="Guided UI/UX, a skill by Eng. Ahmed Samir. An oil-painted desktop and phone share a highlighted action connected by dotted layout guides." width="100%"></a>
</p>

<h1 align="center">Guided UI/UX</h1>

<p align="center"><strong>Make the interface clearer. Prove the task still works.</strong></p>

Guided UI/UX helps your AI agent improve an existing interface around the tasks people use it for. It traces where people get stuck, makes a focused change using the project's design system, and replays the same task to see whether the change helped.

It applies to websites, apps, dashboards, and prototypes. Use it to make the main action easier to find, keep keyboard focus after a layout change, or check that an error message matches what actually happened.

[Install](#install) · [Try it](#try-it) · [Browse the 76 concepts](#76-uiux-concepts) · [Verification](#version-1-verification)

**Version 1 · Prerelease** · [GitHub release](https://github.com/ahmed-samir-alayan/Guided/releases/tag/guided-ui-ux-v1.0.0) · [Changelog](CHANGELOG.md)

## Install

```sh
npx skills add ahmed-samir-alayan/Guided --skill guided-ui-ux
```

For a pinned or manual install, download [the Version 1 ZIP](https://github.com/ahmed-samir-alayan/Guided/releases/download/guided-ui-ux-v1.0.0/guided-ui-ux.zip) or copy the whole [skill folder](../../skills/guided-ui-ux) into the directory your agent uses for skills. Reload your agent's skills or start a fresh session. [Installation guide](../INSTALLATION.md)

The core skill is plain Markdown. Optional instruments use Python 3, and browser instruments use Playwright and Chromium. An agent can also verify the journey with its own supported browser or an appropriate device for a native app.

## Try it

```text
Use Guided UI/UX to improve the order list on phones.
Keep the current design system. Filter for delayed orders, open a result,
and confirm Back returns to the same row with the filter still applied.
```

| Mode | What you get |
| --- | --- |
| **Audit** | A read-only review. See which issues block the task, why they matter, and what to tackle first. |
| **Refine** | A focused change that fits the product, followed by a replay of the affected task. |
| **Verify** | Evidence from the current interface, with observed behavior and any checks still open. |

For whole-product work, the agent groups related journeys, starts with the ones most likely to fail, and applies the checks relevant to each surface.

## 76 UI/UX concepts

The skill has a [catalog of 76 concepts](../../skills/guided-ui-ux/references/concept-index.md). Each entry explains when it applies and how to check it.

| Area | Examples |
| --- | --- |
| [Interaction and recovery](../../skills/guided-ui-ux/references/interactions.md) | Loading states, shortcuts, undo, retries, saved state, and mobile gestures. |
| [Typography and visual craft](../../skills/guided-ui-ux/references/visual-craft.md) | Readable type, optical alignment, stable numbers, touch targets, and layout shifts. |
| [Product and platform quality](../../skills/guided-ui-ux/references/product-quality.md) | Accessibility, Arabic RTL, responsive layouts, search and filters, component states, and performance. |

For example, switching from hours to tasks can leave the number at three. The skill checks the source value, visible unit, and accessible label after the switch and a reload.

## Version 1 verification

| Checked | What passed |
| --- | --- |
| **Regression suite** | 414 checks across 13 suites, covering layout, visual hierarchy, target size, task continuity, saved state, and performance evidence. |
| **Boundary cases** | 12 checks covering invalid inputs, read-only isolation, missing fixture permission, and private identifiers in diagnostic output. |
| **Arabic RTL journey** | A local browser test checked keyboard input, labels after a mode switch and reload, and feedback after a failed save. |

[Run the tests](tests/README.md) · [Download the Version 1 test ZIP](https://github.com/ahmed-samir-alayan/Guided/releases/download/guided-ui-ux-v1.0.0/guided-ui-ux-tests.zip)

### Development comparisons

Development included **26 product-and-round comparisons across 11 rounds**, covering public applications and controlled fixtures.

In one recorded comparison across three products, two masked AI reviewers scored **Guided UI/UX v0.14 at 19.17/24**, **Codex without a design skill at 20.25/24**, and **[Impeccable](https://github.com/pbakaus/impeccable) v4.13.20 at 21.33/24**. The original screens averaged 13.67/24. All 36 task replays across the three setups passed in that sample. The results apply to those tasks and versions. Formal Guided admission requires an independent blind comparison of the submitted version.

## Guided family

[Browse all Guided skills](../../README.md). Use [Guided Tour](../guided-tour/README.md) for in-app walkthroughs or [Guided Build](../guided-build/README.md) for broader implementation.

## Author and license

Made by **Eng. Ahmed Samir** · [@ahmed-samir-alayan](https://github.com/ahmed-samir-alayan). Released under the [MIT License](../../skills/guided-ui-ux/LICENSE).

If it improves your workflow, a GitHub star helps others discover it.
