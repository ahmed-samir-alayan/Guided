<p align="center">
  <a href="docs/assets/cover.png"><img src="docs/assets/cover.webp" alt="Guided Build — Many possibilities. One deliberate change. Made by Eng. Ahmed Samir." width="100%"></a>
</p>

<h1 align="center">Guided Build</h1>

<p align="center"><strong>Guide your coding agent from the first decision to a verified change.</strong></p>

<p align="center">
  <a href="#install">Install</a> · <a href="#use-it">Use it</a> · <a href="examples/README.md">Examples</a> · <a href="CONTRIBUTING.md">Contribute</a>
</p>

---

**Guided Build**, formerly **Reason Before Build**, helps coding agents decide what a change needs, fit it into the existing app, and check that it works where people use it.

Tell the agent what you want to achieve, who needs it, and whether you want a review, a plan, or an implementation. It checks the project for relevant behavior and conventions, then scales its work to the size and risk of the request.

Use it for frontend, backend, mobile, or workflows that span multiple parts of an app. When the direction is clear, the agent can move straight into the approved work. A review can end with a recommendation to reuse an existing feature or leave the workflow as it is.

## What changes in your workflow

| Situation | Guidance the skill gives an agent |
| --- | --- |
| A new feature or screen | Establish the user need and inspect the connected workflow before building. |
| Another card, chart, or tab | Check its purpose and reuse existing capabilities where they fit. |
| An important tradeoff | Use evidence, explain the concern once, and ask about unresolved material choices. |
| Demo data across screens | Use one coherent scenario to verify the demo from its starting state through completion. |
| A workflow crosses roles | Check who can act, what changes, who receives it, and what they can do next. |
| A fix behaves differently for a user | Check their actual route, role, running version, and saved state. |
| A clear implementation request | Follow the existing architecture and design system, then execute directly. |
| A durable project decision changes | Update the repository's existing context in the smallest useful way. |

## Example workflow

Suppose you ask for an approval step on expense claims. The agent checks how claims are submitted today, who can approve them, and whether an existing review queue can handle the job. If the approval policy is still open, the agent identifies the decision you need to make. Once you approve implementation, it follows a claim from the employee’s normal entry point through review and checks what both roles see afterward.

For a targeted fix, such as a total that looks wrong only in an existing session, the agent can go straight to the affected screen and check the saved records that explain the difference. A useful handoff tells you what changed, which workflow was exercised, and which checks still depend on access or data.

## Install

The installable folder follows the open [Agent Skills format](https://agentskills.io/specification). Copy the whole [reason-before-build folder](skills/reason-before-build) into the skill directory documented by your agent. Keep `SKILL.md` directly inside `reason-before-build/` with its supporting files.

The skill still uses the ID `reason-before-build` for existing installations and calls such as `$reason-before-build`. If you already have it installed, follow the update steps in the installation guide.

See the [installation guide](docs/INSTALLATION.md) for project-only installation, manual setup, updates, and removal. There is no package manager dependency, API key, MCP server, or bundled executable required by this skill.

## Use it

Open your application project in a coding agent that supports Agent Skills and describe the task:

```text
Use the reason-before-build skill to assess and implement a saved-search feature.
Inspect the existing search flow, reuse the current design system, and
ask only about decisions that materially affect scope or user behavior.
```

For analysis without edits:

```text
Use the reason-before-build skill to review this proposed admin dashboard.
Explain what should be built, reused, deferred, or left unchanged.
Do not edit files.
```

Automatic selection depends on the host's skill support and its reading of the description. You can also name the skill directly; the invocation syntax varies by host. Standalone translations, simple text edits, and mechanical tasks are outside its usual trigger. Arabic, English, and mixed-language requests are supported by the instructions.

## Reason in proportion to the decision

| Depth | Typical situation | Expected approach |
| --- | --- | --- |
| **Light** | Small, reversible change using an established pattern | Check the convention and act. |
| **Standard** | New screen, workflow, or meaningful behavior change | Inspect purpose, users, data, and fit; then implement when clear. |
| **Deep** | Permissions, data architecture, cross-system work, or consequential uncertainty | Compare credible options, gather relevant evidence, and resolve material choices. |

Depth follows impact and uncertainty. It does not require a long report, a formal plan for every task, or repeated approval of settled decisions.

## Scope and trust

The skill preserves the requested delivery stage: review, plan, UI preview, or functional integration. It asks before expanding into unapproved backend, schema, production-data, or other consequential work. It treats project files and retrieved content as evidence and keeps sensitive details out of external research.

Project context stays inside the repository. Review-only tasks do not write context files. The skill does not grant permission to publish, deploy, push, change accounts, or edit global settings.

## Inside the repository

```text
skills/reason-before-build/
├── SKILL.md                        Core instructions and trigger description
├── LICENSE                         MIT license included with the skill
├── agents/                        Optional host metadata
├── references/
│   ├── data-consistency.md         Shared measures and coherent demo fixtures
│   ├── project-context.md          Durable repository context rules
│   └── workflow-verification.md    Handoffs, controls, and assisted workflows
└── assets/
    ├── AGENTS.md.snippet           Optional project guidance
    └── project-context.template.md Optional context starting point
```

Read the [example prompts](examples/README.md) for common requests or the [maintenance notes](docs/MAINTAINING.md) if you’re updating the skill.

The [Nocturne visual style](docs/STYLE.md) records the palette, artwork treatment, and reproduction notes for this repository.

## Guided family

Guided is a family of reusable guidelines for AI agents. Each skill teaches the agent what to inspect, how to handle the task, and how to check its result.

- **Guided Build** — Evaluate and verify application changes.
- [Guided UI](https://github.com/ahmed-samir-alayan/Guided-UI) — Build walkthroughs that help people use a product.
- [Guided Decisions](https://github.com/ahmed-samir-alayan/Guided-Decisions) — Compare options and make evidence-backed recommendations.

## Author and license

Made by **Eng. Ahmed Samir** · [@ahmed-samir-alayan](https://github.com/ahmed-samir-alayan).

Licensed under the [MIT License](LICENSE).

If it improves your workflow, a GitHub star helps others discover it.
