# Concept index

Screen each group for the supplied surface. Each ID has a fuller explanation and test in its linked catalog. An absent or skipped check needs an applicability or evidence reason.

## [Interaction, navigation, feedback and recovery](interactions.md)

| Surface or trigger | Concepts to screen |
| --- | --- |
| Asynchronous reads and media | R01 loading choice, R06 serve stale while refreshing, R07 pre-rendering, R08 blurred image placeholder |
| Commands and nested actions | R03 command menu, R04 shortcut hints, R20 nested hover safe triangle, R49 combobox |
| Immediate feedback and writes | R02 reversible optimistic updates, R05 undo, R19 idempotent retry, R22 immediate acknowledgment, R24 helpful errors |
| Consent and availability | R21 dark patterns, R15 code autofill when verification uses codes |
| Onboarding and continuity | R23 stable primary actions, R25 saved state, R50 progressive disclosure |
| Mobile interaction | R10 swipe dismissal, R12 Android predictive Back, R13 hit slop, R14 safe-area insets |
| Motion and spatial continuity | R09 view transitions, R11 interruptible animation, R43 trigger origin, R46 stagger, R51 shared element |

## [Typography, layout and visual craft](visual-craft.md)

| Surface or trigger | Concepts to screen |
| --- | --- |
| Dynamic visual geometry | R16 tabular numbers, R26 reserved bold width, R38 layout shift |
| Headings and crop | R17 balanced headlines, R33 middle truncation, R35 line clamping, R45 widow, R52 orphan |
| Reading and localization | R27 text-box trim, R30 fluid type, R32 quotes, R34 hyphenation, R40 x-height, R42 line spacing, R47 line length |
| Fine type and labeling | R28 underline offset, R29 superscript spacing, R31 small caps, R36 kerning, R39 tracking |
| Shape, hierarchy and affordance | R18 continuous corners, R37 optical center, R41 touch target, R44 OKLCH, R48 visible signifiers |

## [Product quality and platform checks](product-quality.md)

| Surface or trigger | Concepts to screen |
| --- | --- |
| Any interactive product | A01 user journeys, A02 information architecture, A03 state coverage, A04 accessible inputs, A07 trustworthy copy, A09 adaptive layout |
| Forms, decisions, accounts and localization | A05 validation, A06 consequences and receipts, A08 permissions and account boundaries, A10 localization and RTL |
| Search and data-heavy work | A11 search, filters and scopes, A12 data trust, A13 tables and bulk actions, A14 offline and jobs |
| Usage context | A15 native desktop conventions, A16 onboarding and contextual help, A17 attention and notification hierarchy, A18 AI interaction if offered |
| Brand, behavior and proof | A19 visual direction, A20 semantic tokens and component states, A21 working density, A22 motion and haptics, A23 performance, A24 regression evidence |

## Application-wide refinement

- [Journeys and failure matrix](journeys.md) for writes, state conditions and fault injection.
- [Vibe-code failure modes](vibe-code.md) for generated and prototype apps.
- [RTL and Arabic](rtl-arabic.md) for bidirectional and Arabic interfaces.

- [Full application refinement](full-refinement.md) for identity, coverage and improvement batches.
- [Semantic indicators and themes](semantic-indicators.md) for color, token propagation, charts and multiple themes.
- [Motion and transitions](motion-and-transitions.md) for coordinated reveals, KPI changes, chart exploration, adaptive overlays and reduced motion.
- [Audit log and scoring](audit-log.md) for severity, evidence, coverage and verified completion.
