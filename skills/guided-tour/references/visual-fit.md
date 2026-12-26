# Visual fit

Load this when the ring, corners, text, or card look wrong in a screenshot.

## Ring

| You see | Cause | Fix |
| --- | --- | --- |
| Ring off by a constant | Measured the wrong box | Target the element whose border you can see, not its wrapper |
| Round ring on a square corner | One radius for all corners | Copy each corner. A square corner stays square. Mixed corners flip sides in right-to-left, so read computed values |
| A faint line where two pieces of the ring meet | Page zoom at an odd step in an old browser | Leave it |
| Ring touches a neighbor | Tight or wrapped controls | `gap: 0`, or a negative gap to draw inside |
| Ring around empty space | A full-width block that holds short text | `fit: 'text'` |
| Marks cut above or below Arabic words | Line height or text box too tight | Line height 1.6 or more for Arabic. `fit: 'text'` adds room. Look at the first and last letters and every wrapped line |
| Two outlines on one control | Tour ring plus the app's focus ring | Give them different colors, or drop the tour ring while the control has focus. Never hide the focus ring |
| Ring on the button, text talks about the form | Scope mismatch | Highlight everything the text names, or split the stop |

## Card

- Compare it with the app's own popover.
- Leave the default if the app has no look of its own. Set the variables if it has.
- Primary is Next or Done. When practice ends and the button changes from Skip to Done, its style must change too.
- Hover, keyboard focus, pressed, and disabled keep one size.
- Exit has words, or an icon with a translated name.
- When text is long or zoomed to 200%, the text scrolls and the buttons stay.

## Language and direction

- Place by start and end, not left and right.
- Switch language in both directions with the tour open. Text, progress, button names, direction, and card position must all change. The step and the focused button must not.
- Do the same with the chapter list open: titles, the resume row, and accessible names.
- Keep numbers, codes, and Latin names readable inside right-to-left text (`dir="ltr"` on the value).

## Small screens

The auditor looks at 360 x 640 and 320 x 568. Also look with the longest language and with an error showing. If card and target still do not fit: use `fields` for a form, shorten the text, ring a smaller part, then split the stop.

## Judge it hard

Look at `sheet.png` and answer each with yes, or fix it:

1. Do I see where to look within one second?
2. Is everything the text names visible and lit, or at least not covered?
3. Is there one strong button at most, and does a blocked one look blocked?
4. Do the card's font, corners, and colors belong to this app, in light and dark?
5. In right-to-left, do the ring, the card's edge, Back, and the progress line all mirror?
6. Is the text shorter than three lines on a phone?
