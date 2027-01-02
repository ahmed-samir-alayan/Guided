# Status colors, themes and charts

**Goal:** anyone can tell every status apart at a glance, in every theme, without relying on color.

## Rules

1. Make each state readable without relying on color. For compact status sets use **color + distinct shape or icon + visible text**. Keep clear plain-language messages simple. Confirm semantics from a legend, product data or documented mapping first.
2. Visible on every theme and surface: text 4.5:1, marks and required borders 3:1, measured on the real background (including hover, selected row, overlay).
3. One source of tokens, keyed by stable status ID (never by label, row order or chart index). Each theme sets its own foreground; one hex rarely works on both light and dark.
4. Severity colors are separate from brand and category colors. Success, disabled and unknown keep their own meaning; unknown is not zero.

## Which colors

Keep the product's approved semantic tokens if they pass the rules. If they fail, adjust lightness within the same hue and tell the user. For an unstyled four-level severity scale consider [indicators.css](../assets/indicators.css) (values in [indicators.json](../assets/indicators.json)): circle Low, triangle Medium, diamond High, octagon Critical.

With the preset, default to the filled badge (class `solid`): its four fills stay far more distinct than colored text, especially on light backgrounds.

Check any palette, theirs or this one: `python scripts/palette.py tokens.json`. Color alone cannot separate four text colors for every kind of color blindness, especially on white, which is why rule 1 is not optional.

## Apply and prove

- Find every consumer: badges, dots, tables, toasts, form validation, charts, legends, tooltips, maps, exported images, mobile or native copies. Search hex, RGB, HSL and old aliases; confirm the role before replacing.
- Switch theme live with overlays and charts open: marks, legends, gridlines and tooltips update without losing filters.
- View once in grayscale and with `forced-colors` (Windows high contrast).
- **Propagation test:** change one token to an obvious temporary value, build, confirm every consumer follows and unrelated colors do not, restore it, rebuild, and confirm no temporary value remains.

Sources: [use of color](https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html), [text contrast](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html), [non-text contrast](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html), [design tokens](https://designsystem.digital.gov/design-tokens/).
