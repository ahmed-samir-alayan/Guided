# Platform and regression checks

Use an existing test harness where possible. Capture the original behavior, relevant conditions and fixture. Choose probes for the changed behavior and its consumers.

| Surface | Probe the normal entry and highest-risk variations |
| --- | --- |
| Website | Follow deep links and Back/Forward, keyboard focus order, pointer/touch as relevant, narrow layout, zoom, forms and failure/retry. Test dynamic content movement, reduced motion and route fallbacks if applicable. |
| Web dashboard | Verify role, filter scope, sorting, selection, bulk actions and export against fixture data. Test empty, zero, stale or partial results, narrow layout, keyboard and background job states. Check data after refresh when relevant. |
| iOS and Android | Use the supported OS and simulator or device where possible. Verify native Back or gestures, IME, safe areas, rotation, text scaling, interrupted tasks, permission decisions and foreground/background resumption. Verify VoiceOver or TalkBack and haptics on an appropriate runtime when relevant. Assess each platform independently. |
| Desktop app | Exercise normal OS menus and shortcuts, keyboard focus, window resize and scaling, dialogs, repeated work, and file or clipboard flows if present. Use the appropriate OS and assistive tools where applicable. |
| Static screenshots or design | Check visible copy, hierarchy, density, alignment, apparent consistency and visible states. Mark runtime or system behavior as unverified when access is missing. |

## Acceptance and regression

1. Record pre-change result, build, device/viewport, input method, relevant fixture and steps. Include the destination, measurable status or underlying record when meaningful.
2. After editing, repeat the same scenario. Compare screenshots, focus sequence, telemetry, traces or fixture outcome as applicable. If metrics matter, compare actual work and perceived waiting independently.
3. Probe a neighboring flow and a different consumer of a changed shared component, if either exists. Choose realistic adverse cases such as rejection, repeat activation, reassignment, interrupted motion or dirty state. Include native settings, large text, contrast and reduced motion only as relevant. Keep web lab results, web field measurements and native traces distinct.
4. Record regressions as absent in the exercised cases, fixed with rerun evidence, open, or unverified. Fix any caused critical regression within scope or restore the previous behavior before considering the feature complete. Preserve the before and after evidence and any environmental limits.

## Reviewer handoff

Return a coverage map of routes, roles, platforms, fixtures and states. For each issue return location and concept IDs, tested setup, steps, actual outcome, expected outcome, impact and priority, verification level, acceptance scenario and evidence path. Note plausible risks separately from reproduced bugs. For a large check group provide counts and exceptional IDs. A shared visual or interaction fix should have at least one representative consumer spot check beyond the original case, when available.

Sources for targeted verification include [WCAG 2.2](https://www.w3.org/TR/WCAG22/), [WAI evaluation](https://www.w3.org/WAI/test-evaluate/), [Apple accessibility guidance](https://developer.apple.com/design/human-interface-guidelines/accessibility), [Android app accessibility testing](https://developer.android.com/guide/topics/ui/accessibility/testing), [Windows keyboard interactions](https://learn.microsoft.com/en-us/windows/apps/develop/input/keyboard-interactions), and [Core Web Vitals](https://web.dev/articles/vitals).

## Input and stability pairs

| If this changes | Exercise these separate scenarios |
| --- | --- |
| Menu, overlay, calendar, aligned CTA or floating control | With keyboard, traverse trigger → menu → destination → submit/close → restored focus. With pointer, take the same real journey end-to-end. Test nested popup/dismissal and confirm the actual control receives the pointer where drawn (browser hit testing or native interaction). Separately test touch where supported. |
| Size-sensitive geometry | Open at narrow size, then open at wide size and resize while the overlay or task is active. Verify visibility, scrolling, target bounds, draft and focus. Include long content, safe areas and reflow where they affect controls. |
| Critical save, export or mutation | Test valid outcome and bad/missing input or retry. Verify authoritative record or downloaded contents and scope, repeat activation, browser back and refresh where relevant. Also interrupt a pending request before an HTTP response, then retry the same action. Verify its pending state is released while independent actions on the same item remain operable. For overlapping actions, reverse completion order. Check fallback server behavior when a normal supported path bypasses client-only handling. |
| Theme, semantic token or motion | Use the same data in both themes and with reduced motion, then toggle while in use. Check accessible text plus charts or alternative renderers, pointer/focus during transition, selection and stability. |
| Full refinement integration | Use fresh state, reopen one changed primary task, repeat a changed action, test a neighboring route and exercise a clean pass with an independent reviewer when practical. Freeze the final patch for this pass. |

A regression is a scenario that worked on the baseline and fails after the change. An existing distinct failure that remains after the edit belongs in open findings. Reproduce proposed regressions on both versions before crediting or blaming a patch. A passing keyboard or automated assertion does not replace a pointer check when both inputs are supported.

For performance-sensitive layout and deferred lists use [performance review](performance-review.md). Confirm a real distant control can be activated on both compact and larger devices after scrolling. Verify record membership and correct interaction outcomes independently of timing.
