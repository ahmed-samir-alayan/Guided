# Full application refinement

## Product context and identity

Identify the repeat job, first useful outcome, business rules, product vocabulary and supported inputs. Build a small identity reference from representative screens and the existing design system. Record brand palette and typography, characteristic component shapes, layout density, navigation hierarchy, UI voice and native conventions. Record route and deep-link behavior, persisted data and export scope, permissions, and established keyboard shortcuts. Distinguish an identity choice from drift across independently built screens. Prefer consolidating drift onto the recognizable product language. Keep special-purpose layouts and meaningful semantic variants.

Interpret broad improvement as permission for scoped UX fixes in the editable app. Treat rebranding, changing the product promise, replacing an architecture, adding a paid dependency or moving existing data as separate decisions when they become material. Use test data to verify operations. Preserve working defaults and existing integration contracts.

## Coverage map

1. Enumerate screens from router, menu, role gates, URL patterns and app settings. Follow initial and repeat journeys in the runnable product. Inventory nav levels, tabs, modal/drawer/sheet variants, alert surfaces, charts and responsive alternatives. Include hard-to-find routes and lower-traffic consequential tasks.
2. Match the visible inventory to source, tokens and shared components. Inspect state branching and distinguish separate implementations that happen to look similar. Classify each route as observed, source-inspected, inaccessible or deferred. For shared interactions, verify the common behavior and sample distinct consumers. Expand coverage for a consumer with its own logic.
3. For important journeys, cover input, loading, empty/zero, no results, disabled/denied, error, retry, save, cancel, interruption and restored state where applicable. Use realistic data length and volume. Test first-use and repeat-work paths. Compare large and small layouts, text scaling, theme and motion settings. Report assumptions about roles and supported platforms.
4. Capture base screenshots and user outcomes before changing an area. Use stable evidence IDs and repeat the same data, theme, viewport and state afterward. Measure repeat-task efficiency only where a controlled observation or user evidence supports it.

## Acceptance questions

| Area | Questions to answer and verify |
| --- | --- |
| Product and navigation | Can a new user find the next action and tell where they are? Can a repeat user return to the same scope, filters, selection or draft where intended? Does Back behave consistently across a deep link, a dialog and the surrounding navigation? |
| Control and real work | Do controls honor the intended role, work with appropriate inputs, and communicate pending, confirmed and failed states? Check repeated submission, overlapping actions on the same record, conflicts, cancellation, undo, no-results recovery and error context. Where request failure can strand a control, test retry after a transport failure as well as an error response. Verify data and downloads directly. |
| Visual hierarchy | Does the action hierarchy reflect the task? Compare actual pages for whitespace rhythm, consistent typography, text density, line wrapping, icon alignment, border/radius treatment, grid alignment, uncertainty and empty states. Use realistic examples rather than placeholder-only polish. |
| Shared design | Trace components through rest, hover, focus-visible, active, selected, disabled, pending, success, error and empty where meaningful. Centralize repeatedly divergent tokens or state behavior when the existing architecture offers a clear path. Identify isolated consumers and alternate themes. |
| Content and trust | Delete filler and misleading success language. Keep primary labels specific, data definitions and error recovery visible, and authoritative values timely. Distinguish simulation from persisted outcomes. Preserve product meaning and language conventions. |
| Visual feedback and motion | Start with high-frequency actions and state change. Choose a small set of recognizable patterns that reinforce meaning. Verify direct input, reduced motion and actual responsiveness. |
| Visual accessibility | Verify labeled controls, focus and text contrast, non-color cues, reading order, zoom, locale and right-to-left where supported. Record visual, accessibility-tree and actual assistive technology observations separately. |

## Passes and stability

- **First pass** covers the app inventory, baseline and ranked decisions. Fix blocked tasks, incorrect outcomes, accessibility and recovery before optional effects.
- **Second pass** improves consistency and craft across related screens, prioritizing high-value visual or interaction defects. Validate batches before integrating. Preserve healthy routes and guards.
- **Stability pass** uses a fresh login or fixture, a second repetition of changed paths and at least one adjacent journey. When available, use an independent tester and a held-out variation such as an interrupted update or keyboard-to-pointer handoff. Record new issues by cause, fix or revert the relevant change and rerun. For a long trial requested by the user, record platform, scenario, run conditions, time span, findings and whether coverage is controlled testing or actual observation. Choose a defined trial period with the user's available build and access where needed.
