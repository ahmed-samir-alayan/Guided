---
name: guided-tour
description: Build, design, or fix in-app UI tours, spotlights, coach marks, and interactive walkthroughs for a dashboard tab, workflow, app screen, or browser extension popup, settings page, or side panel. Use for a quick overview, a task guide, a deep tour, or a review of an existing guide.
license: MIT
metadata:
  author: "Eng. Ahmed Samir"
---

# Guided Tour

Build guidance people can start, leave, and revisit on their own terms. Teach a real task or orient users in a specific part of the app. Use the app's language, controls, permissions, and design system.

## Start in the user's context

1. Identify the requested deliverable first. For a skill-improvement request, use [learning from a trial](references/verification.md#learn-from-a-trial-when-requested) and edit the skill. Treat the trial app and its approved files as evidence, using isolated copies for any experiments. For a tour build or fix, edit the guide in the available project and verify it through the app's launcher. For design or review, deliver the requested plan or findings from the available evidence.
2. For tour work, identify the learner's goal and locate the named or active surface from the current preview, screenshots, project files, or conversation. Confirm the route or extension entry point, audience, live labels and behavior, and local project instructions. Inspect the nearest approved guide and the host components it uses. Reproduce the reported state before revising when possible.
3. Honor explicit depth. Otherwise choose the smallest mode that accomplishes the goal. Use the named surface and relevant audience as the scope. Ask one focused question only when an unresolved choice would materially change the target surface, audience, outcome, or effort. Make ordinary decisions from the project and proceed without a planning checkpoint. Read [planning](references/planning.md) for mode examples, step design, and when to offer a user-facing choice.

| Mode | When to choose it | What it guides |
| --- | --- | --- |
| **Overview** (Quick, Abstract) | The user wants to understand a tab or find an action. | One contextual hint or a few spotlights on meaningful UI regions, their purpose, and where to start. |
| **Standard** (Medium) | The user wants to accomplish a specific task. | The main path from starting state to a recognizable result, with optional practice where it helps. |
| **Deep** (Detailed) | The user asks for full coverage or needs to learn a workflow with meaningful branches and prerequisites. | Task-based chapters covering each relevant capability, the main path, role and state variations, and useful recovery. Spotlight a control when operating it teaches a capability. |

## Build a complete guide

- Before writing steps, map meaningful actions to their live surface, visible state, and observable result. Walk an orientation in reading order from the header and practice in task order. For a Deep guide, reconcile the chapter map against the live actions, including distinct outcomes under similar labels. Reconcile and retest affected chapters when the underlying UI changes.
- Identify a live host reference for the launcher, card, and controls. Reuse the host's components, tokens, translations, and interaction conventions. Reuse its tour engine if present and keep per-workflow steps and anchors near the feature. When a pattern is missing, build the smallest addition using the nearest host pattern. Keep the working result available for visual review. Apply shared changes only within the requested scope.
- Put an opt-in launcher where the learner needs help. Wire each step to a real region, control, or state, and define its completion and fallback. Keep the card, target, and visible exit reachable together. Let the learner perform practice with their usual input methods. Advance only on the expected result. Keep the system responsive while a target loads and release all tour-owned state on exit. Preserve work the learner performed.
- Match the highlight to the instruction's scope and open the real reader, menu, or form when teaching its contents. At the step where a control is taught, show its current label and explain its outcome. Keep the target and guide navigation usable together in the active surface.

Read [implementation](references/implementation.md) before editing the guide. Use its host-comparison, surface, lifecycle, and accessibility guidance where it applies.

## Verify and improve

- Read [verification](references/verification.md). Before delivery, run every in-scope step from the actual launcher in a representative configuration when possible. Check the visible target and instruction, measure and inspect high-risk placements, and perform practice with the real controls. For input or layered UI, verify that focus, dismissal, and status feedback still work after the viewport or surface changes. Fix observed in-scope issues and rerun their cases, including a prior guide if shared behavior changed.
- Open the exact preview or package you will hand back after the final edit and verify its launcher and latest changed behavior. Use [the delivery checks](references/verification.md#judge-delivery-readiness) to distinguish host fit and task completion from gaps in visual or platform evidence. Keep a compact evidence record for implementations or revisions.
