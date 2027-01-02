<p align="center">
  <a href="assets/cover.png"><img src="assets/cover.webp" alt="Guided UI/UX, a skill by Eng. Ahmed Samir. An oil-painted desktop and phone share a highlighted action connected by dotted layout guides." width="100%"></a>
</p>

<h1 align="center">Guided UI/UX</h1>

<p align="center"><strong>Make the interface clearer. Prove the task still works.</strong></p>

<p align="center">
  <a href="#install">Install</a> · <a href="#try-it">Try it</a> · <a href="#version-1-verification">Verification</a>
</p>

Guided UI/UX gives your AI agent a repeatable workflow for improving an existing product. It starts with what someone is trying to do, keeps the product recognizable, and checks the same task after the change. Use it on an existing dashboard, storefront, mobile app, or other interface where a screen can look right and still get in the way.

**Version 1 · Prerelease** · [GitHub release](https://github.com/ahmed-samir-alayan/Guided/releases/tag/guided-ui-ux-v1.0.0) · [Changelog](CHANGELOG.md)

This first public version is ready to try. Guided family admission is pending an independent blind comparison.

## What it helps with

| Mode | What you get |
| --- | --- |
| **Audit** | A prioritized review of a screen or journey, backed by what the agent could observe. This mode is read-only. |
| **Refine** | A focused visual or interaction change that fits the product, plus a replay of the affected task. |
| **Verify** | A check of the actual result, including relevant states such as keyboard use, narrow screens, Arabic RTL, reload, and recovery from failure. |

For example, a settings screen can show the same number after a mode change while silently keeping the old unit. Guided UI/UX asks the agent to switch modes, check the visible and accessible labels against the source, then reload and confirm the saved state. The same workflow helps with hierarchy, responsive overflow, focus, feedback, motion, and perceived speed.

Use [Guided Tour](../guided-tour/README.md) for help or walkthroughs inside the product and [Guided Build](../guided-build/README.md) for a broader implementation.

<img src="assets/metric-switch.webp" width="340" alt="Arabic RTL example showing three tasks after switching modes and reloading.">

*Local demo. The value stays at 3 after switching modes and reloading. The displayed unit correctly changes from hours to tasks.*

## Install

```sh
npx skills add ahmed-samir-alayan/Guided --skill guided-ui-ux
```

For a manual or pinned install:

1. Download [guided-ui-ux.zip](https://github.com/ahmed-samir-alayan/Guided/releases/download/guided-ui-ux-v1.0.0/guided-ui-ux.zip), or copy the whole [skill folder](../../skills/guided-ui-ux).
2. Put the extracted `guided-ui-ux` folder in the skill directory documented by your agent. Keep `SKILL.md`, `references/`, `scripts/`, and `assets/` together.
3. Start a fresh session or refresh skills in your agent, then ask for Guided UI/UX by name. See the [Guided installation guide](../INSTALLATION.md) for general setup.

The core skill is plain Markdown and follows the Agent Skills format. Optional instruments use Python 3. Browser-based checks also use Playwright and Chromium, or the agent can verify the journey with its own supported browser. Native flows need an appropriate device or simulator to verify native behavior.

## Try it

```text
Use Guided UI/UX to improve the order list on phones.
Keep the current design system. Filter for delayed orders, open the third
result, and confirm Back returns to the same filtered row.
Check the same journey after changing the layout.
```

For a read-only review, ask for **Audit** and describe the task people struggle with.

## Version 1 verification

| Checked | What passed |
| --- | --- |
| **Regression suite** | 414 checks across 13 suites, including layout, visual hierarchy, target size, task continuity, saved state, and performance evidence. |
| **Boundary cases** | 12 checks covering invalid inputs, read-only isolation, missing fixture permission, and private identifiers in diagnostic output. |
| **Arabic RTL journey** | A local browser test checked keyboard input, labels after switching modes and reloading, and feedback after a failed save. |

The tests run against disposable fixtures. See the [test guide](tests/README.md) to reproduce them, or [download the Version 1 tests](https://github.com/ahmed-samir-alayan/Guided/releases/download/guided-ui-ux-v1.0.0/guided-ui-ux-tests.zip).

### Development comparisons

Development included **26 product-and-round comparisons across 11 rounds**, covering public applications and controlled fixtures. Cases included dense workspaces, RTL, responsive layouts, and whether an interaction leaves the right result after saving and reloading.

In one recorded comparison on three products, two masked AI reviewers scored **Guided UI/UX v0.14 at 19.17/24**, **Codex without a design skill at 20.25/24**, and **[Impeccable](https://github.com/pbakaus/impeccable) v4.13.20 at 21.33/24**. The original screens averaged 13.67/24. All 36 task replays across the three setups passed in that sample. The ranking is specific to those tasks and versions.

## Author and license

Made by **Eng. Ahmed Samir** · [@ahmed-samir-alayan](https://github.com/ahmed-samir-alayan). Released under the [MIT License](../../skills/guided-ui-ux/LICENSE).

If it improves your workflow, a GitHub star helps others discover it.
