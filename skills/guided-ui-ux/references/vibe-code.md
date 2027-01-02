# Failure modes of generated and quickly built apps

These apps usually look finished on the first screen with the happy path only. Assume nothing works until exercised.

| Area | Look for | Better |
| --- | --- | --- |
| Fake function | Buttons with no handler or only `console.log`; `href="#"`; tabs, filters or search that change nothing; "coming soon" | Wire it, or remove or clearly disable it (ask before removing a promised feature) |
| Fake truth | `Math.random()` metrics, hard-coded charts, "Updated just now", `setTimeout` that reports success, seeded people shown as real | Show real data, or label it as demo; show the actual update time or none |
| Silent failure | `.catch(() => {})`, success before the response, `alert()` for everything | State from the real result, inline error with retry |
| Missing states | No loading, empty, error, disabled or first-use view | Design each once as a shared component |
| Persistence | Data gone on refresh; secrets or tokens in front-end code or storage | Say what is saved and where; report security issues separately and prominently |
| Injection | User text placed with `innerHTML` / `dangerouslySetInnerHTML` | Render as text; flag as a security finding |
| Semantics | `div` with click handler, inputs labelled by placeholder, custom dropdown or modal without keyboard support | Native `button`, `label`, `select`, `dialog`, or an accessible library already in the project |
| Drift | Several button styles, near-identical grays, random spacing and radii, a different layout per page | Consolidate to tokens and shared components |
| Generic look | Every block in an identical card, gradient hero and emoji icons unrelated to the product, equal weight on everything, centered dashboard text | Hierarchy from the user's task; one primary action per view; a single icon set |
| Copy | Lorem ipsum, "John Doe", marketing filler inside a tool, "Something went wrong" | The product's own nouns; say what failed and what to do |

Security, privacy and data-integrity problems found on the way are outside pure UI scope but must be reported even when not fixed.
