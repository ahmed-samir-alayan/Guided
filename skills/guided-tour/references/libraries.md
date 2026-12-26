# When the app already uses a tour library

Load this for driver.js or React Joyride. Checked on 24 December 2026 against driver.js 1.14.0 and React Joyride 3.2.0. Look at the version in the app's lockfile first. Both were still the newest releases on that day. Older versions lack many of these options. Do not upgrade without the user's yes.

driver.js 1.14 also ships `driver.js/hints` and `driver.js/checklist`. When the app has driver.js, use those for a hint or a checklist, and keep the rules in [patterns.md](patterns.md#do-not-nag).

The auditor knows both: set `"engine"` to `"driver"` or `"joyride"` and list every step with its `target`. Neither library follows a learner who acts early. On the step before a practice, listen for the same result and jump past it.

## driver.js

| Need | Use |
| --- | --- |
| Wait for a real save | `popover.instruction` (locks Next) and `driver.advance()` on the app's event |
| Listener ends with the step | `onHighlighted: (el, step, { signal, driver }) => …`, pass `signal` |
| Old save after reopening | Not covered by `signal`. Compare operation ids yourself |
| Late or removed target | `waitForElement`, `waitForRemovedElement`, `onElementMissing` |
| Open menu beside the target | `allowedElements` |
| Page stays usable | `allowPageInteraction: true` |
| No accidental exit | `overlayClickBehavior: 'none'` (default closes) |
| Focus back on the launcher | `onDestroyed`. By itself it returned to the last control used in the app |
| Right-to-left | `side: 'left'` and `'right'` are physical. Swap them yourself |

The default close mark measured 1.5:1 contrast. Set `.driver-popover-close-btn { color }`.

## React Joyride 3

| Need | Use |
| --- | --- |
| Close means exit | `closeButtonAction: 'skip'`. The default `'close'` moves to the next step |
| Escape means exit | `dismissKeyAction: false` and your own Escape handler that calls `controls.skip()`. No built-in value ends the tour |
| Overlay click does nothing | `overlayClickAction: false` (default closes the step) |
| No beacon first | `skipBeacon: true` |
| Wait for a real save | `buttons: ['skip']` on that step, then `controls.next()` when the app confirms and `controls.info().index` is still that step |
| Use the form during practice | `disableFocusTrap: true` on that step. The tooltip traps focus by default |
| Load something first | `before` returns a promise, limited by `beforeTimeout` (5000 ms) |
| Late target | `targetWaitTimeout` (1000 ms). Then the `error:target_not_found` event |
| Focus back on the launcher | On `tour:end`, focus it |
| Translated buttons | `locale` |

## Any other engine

Keep its look and its step format. Check it against the gotchas in SKILL.md, add only what is missing, and give the auditor `{ "card", "ring", "next", "exit" }` selectors.
