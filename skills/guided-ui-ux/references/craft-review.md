# Visual refinement that preserves identity

Evaluate real rendered states. Use the existing typography, motion language, vocabulary, shape and density as constraints. Compare one good screen from the product with one weak screen. Identify what should stay recognizable before changing tokens. Where no consistent system exists, derive a small local set from recurring values.

## Review one screen in three passes

1. **First glance.** With real data, identify the subject, the next useful action and anything requiring attention. Hide the labels temporarily in a local copy to inspect visual weight. A decorative illustration or disabled button should not win. Restore labels and check that the visible copy explains the consequence.
2. **Working pace.** Follow a repeated task using keyboard, pointer or touch. Note scanning distance, backtracking, repeated decisions, avoidable scrolling and shifts after content loads. Check empty, typical, crowded and interrupted states. Preserve expert shortcuts and information density where they help.
3. **Detail.** Align common baselines, icon optical centers, gutters, numbers, units and control heights. Reserve geometry for dynamic content. Inspect descenders, Arabic marks, display zoom and long translated labels. Check both themes plus focus, selected, pending, disabled and error states together.

## Choose a change with a falsifiable benefit

| Symptom | Small experiment | Evidence to keep or revert |
| --- | --- | --- |
| Dashboard of indistinguishable cards | Group by decision, demote secondary chrome, align comparable numbers, keep units and age | Find the exception and its owner, then drill down and return without losing filters |
| Every control looks primary | Give the next step clear emphasis, group secondary actions, separate destructive actions | First useful action identifiable, cancel still discoverable, no extra steps |
| Dense data becomes cards on phones | Preserve priority fields and row identity, offer secondary details or a named scrolling region | Compare two records, access every field, operate controls without horizontal page scroll |
| Empty or error panels look like zero data | Distinguish first-use, filtered empty, failure and stale data with matching recovery | Clear filters, retry and keep previous context where safe |
| Decorative animation delays use | Keep one meaningful transition, interrupt it on new intent, provide a quiet variant | Measure input readiness and completion separately on matched hardware. Repeat with reduced motion |
| Form feels unfinished | Establish label, helper and error rhythm, keep action placement stable while content grows | Trigger validation, increase text size and open keyboard. Focus and error remain reachable |

Record the evidence as observed layout or task steps. A screenshot cannot prove preference or faster human performance. If two choices are equally usable, keep the existing convention. A controlled visual comparison can support a design recommendation without claiming conversion uplift. For unbranded prototypes, show two small alternatives only if a real product decision remains.

## Comparison discipline

Use matched content, scroll position, fonts, viewport, theme, motion setting and state. Compare one representative frame for each materially distinct layout plus the highest-risk edge. Avoid approving crops that hide siblings or adjacent controls. Review at actual size. Recheck intentional changes and unexpected changes independently. Revert a flourish that causes frame drops, delays input, obscures focus, changes meaning or makes the page harder to scan.

## Verify the visible state

For a custom checkbox or switch capture the same focused label before, after Space and again after restoring. Check both the underlying checked value and the visible track or icon. A styled proxy may have a focus ring while showing exactly the same pixels when selected. Check label activation, disabled state and theme changes. See the binary state comparison in [instruments](instruments.md). A fixture described as healthy still needs verification.

For compact, dense applications, see [mobile visual refinement](mobile-visual.md). Compare first useful action and visible record density at matched viewport scale; confirm that the user can compare information and reach all fields after refinement.
