# Arabic, RTL and bidirectional text

Check both live and reopened content with the [editing and navigation checks](continuity.md). Equal text and correct computed direction are insufficient evidence for a date, time or identifier. A wrapped token may still be readable. Inspect its lines independently.

Test with real Arabic content mixed with English names, IDs, numbers and punctuation. A mirrored English screen is not a localized product.

| Check | Expected |
| --- | --- |
| Root | `lang="ar"` and `dir="rtl"` set on `<html>`, switching together with the language |
| Layout | Logical properties (`margin-inline-start`, `inset-inline-end`, `text-align: start`) instead of left/right; grids, drawers, breadcrumbs and steppers follow reading order |
| Icons | Back, forward, next and reply arrows mirror; logos, media controls, checkmarks and clocks do not |
| Mixed direction | Phone numbers, emails, URLs, codes and user names wrapped in `<bdi>` or `dir="ltr"`/`dir="auto"`; inputs for them are `dir="ltr"`, aligned to the layout |
| Type | An Arabic-capable font with a stated fallback; no letter-spacing on joined script; uppercase styling carries no meaning; line height about 1.6–1.9 for running text; check that marks are not clipped |
| Size | Arabic often needs slightly larger text than Latin at the same nominal size; compare visually |
| Numbers and dates | Choose a digit family for localized display fields, preserving canonical technical tokens; format with `Intl`; correct currency placement |
| Grammar | Arabic has six plural forms: use `Intl.PluralRules` or ICU messages, never "count + noun" |
| Wording | One term per concept and one form of address across the app; translate meaning, not word order; buttons stay short |
| Charts and tables | Decide axis direction deliberately and keep legends, tooltips and column order consistent |
| Switching | Toggle language on every major screen: no stale direction, untranslated strings, overflow or lost form input |

`probe.py` catches only the basics (root direction and language, letter-spacing, bare phone numbers, physical CSS properties in source). The rest needs eyes on the rendered screens.
## Prove visual order separately from stored text

A string can be correct in the source, screen reader or clipboard but reversed on screen. Test at least one date inside Arabic prose, a short identifier in a narrow column and a technical token in a detail, log or tooltip. Use synthetic examples such as 2026-12-14 and QA-27/B. Inspect punctuation, nearby parentheses, signed values and both digit families. Keep machine IDs, URLs, ISO fields and source code exact. Localize human-facing dates and labels to the product contract. Do not convert identifiers to localized digits.

1. Check raw value, rendered order, accessible text and the actual selected or opened ID separately. Use a real Arabic sentence with diacritics. A direction attribute alone is insufficient.
2. Prefer semantic isolation at the point where the value is rendered, including initial HTML when feasible. For a known LTR technical run use a narrow bdi with explicit ltr. For unknown free text consider auto. Avoid reversing source strings, inserting invisible control characters into copied values or changing an entire Arabic table to LTR. Do not rewrite arbitrary user markup with a broad regex. Keep multi-line logs usable and isolate individual technical runs where needed.
3. Test fresh narrow and fresh wide loads independently, then cross the breakpoint in both directions. A wide page opened after a phone can inherit repairs that never run on desktop. Recheck after sorting, filtering, detail expansion, URL reload and switching to the other locale. Preserve stored settings and the state of the active task.
4. Translate generated headings, status labels, counts, resets, empty results, log toggles, tooltips and accessible names. Keep raw machine detail and diagnostic traces intact. For generated plurals exercise 0, 1, 2, 3, 11 and 100 to cover all six Arabic categories. Verify a meaningful status never depends on color alone.

### Optional browser evidence

Import inspect_token from scripts/visual.py in a local sync Playwright test. Pass a unique locator containing one occurrence of a synthetic, compact ASCII token. The probe measures horizontal glyph box centers, same-line continuity and possible clipping without scrolling. A wrapped value is not proof of reversal. The 2 CSS px center tolerance may misclassify mixed baselines. Manually check unusual clipping at the document root and body. Inspect the rendered token separately in a screenshot. A valid LTR order does not establish readability, full visibility or correctness. The helper does not verify Arabic shaping, OCR, native controls, canvas, occlusion, font contrast, spoken output or clipboard data. It emits no literal page text. Use capture_position and compare_position on the same logical target with the viewport, nested scroll and zoom held fixed. Neither tool sends input.

## A second placement matters

For editable content, verify pointer placement with the [write and undo check](composition.md#challenge-the-writing-surface). Correct pixels and a successful reload alone cannot establish accurate editing.

A short technical run that fits at the very end of a mixed title may split when put between two Arabic words. Use one example at a line edge and one in the middle with text on both sides. Inspect the glyph positions rather than relying on the computed direction of the whole container. Keep a short ID or date together when it fits, using isolated inline content with the correct base direction. Preserve the original accessible name and literal copied value. Never apply a global no-wrap rule to arbitrary user text. Long values still need a usable wrapping or overflow strategy. Prefer rendering safe text nodes or native semantic runs at the source of display. Do not mangle live input, selections, serialized content or user text with inserted directional characters.
