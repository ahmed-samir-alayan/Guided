# Demo: River log

A small bilingual app that shows what the skill builds. Volunteers test river water and save readings. [Open the live demo](https://ahmed-samir-alayan.github.io/Guided/docs/guided-tour/demo/).

From the repository root:

```sh
python3 -m http.server
```

Open `http://localhost:8000/docs/guided-tour/demo/`.

| Try | See |
| --- | --- |
| **Guides**, then **Record a sample** | A real task. The highlight goes from the button to the field, to Save, and to your new row |
| Switch the language or tick **Dark** while a guide is open | The same step, mirrored and restyled |
| **Make the next save fail**, or **Slow connection** | The step stays, and your number is still there |
| Press Cancel, or save before the guide asks | The guide goes to the step that fits |
| **Skip practice** | The last card does not claim that you saved something |
| Type letters into the pH field twice | A small dot offers the rule. Nothing opens by itself |
| **Your first day** | A list that ticks from what you really did |
| **What's new** | A dot, a short list, and the dot is gone |
| **Less motion** | Fades in place of glides |

The box at the side lists every event the guide reports. Nothing leaves the page.

| File | Shows |
| --- | --- |
| `tours.js` | How the steps connect to the app |
| `demo.js` | The app, its checklist, hint, and news |
| `demo.css` | How the app's colors map to the guide, in one block |
| `tour-audit.json` | The audit config |

To audit it:

```sh
python3 skills/guided-tour/scripts/audit_tour.py docs/guided-tour/demo/tour-audit.json --serve .
```
