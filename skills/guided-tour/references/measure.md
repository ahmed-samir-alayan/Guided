# Measure

Load this when the user asks whether a guide helps, or wants events.

**Ask before you add any tracking.** Say what is sent, where, and for how long it is kept. Without a yes, stop at the callback and a local log.

## Events

The engine sends nothing anywhere. It calls `onEvent` with ids and times, never with text or typed values.

```js
createTour({ onEvent: (e) => track('guide', e), ... })
// { type, tour, step, index, reason, ms, stepMs }
```

| `type` | Means |
| --- | --- |
| `start` | Opened. Compare it with how many people had the launcher in view |
| `step` | A card was shown |
| `practice` | The app confirmed the real action. The most useful one |
| `skip` | "Skip practice" |
| `missing`, `unavailable` | A target never came. A fault, so alert on it |
| `exit` | Left, with `reason`: `exit`, `escape`, `context` (route changed), `replaced` |
| `complete` | Reached the end |

Hints send `offer open done used left`. Checklists send `item done hide complete`. Send the app version and language with each, and no name, email, or field content. Honor the app's consent state.

## What success is

Finishing the tour is not the goal. **Doing the task without the tour is.**

| Question | Number |
| --- | --- |
| Does it teach? | Of people who had the guide, how many did the task again within 7 days with no guide open? Compare with people who never opened it |
| Does it help now? | `practice` / `start`, and minutes to the first real result |
| Is it needed? | `start` / people who saw the launcher |
| Does it hurt? | Errors and support messages on that screen, before and after |

People who open a guide differ from those who do not, so a plain comparison shows a link and not a cause. For a cause, show the launcher to a random half.

## Read the funnel

Put the steps in a row with the share that reached each one, and the median `stepMs`.

| You see | It means | Do |
| --- | --- | --- |
| A big drop at step 1 | It opened when nobody wanted it, or it looks long | Check the launcher and the first words |
| A drop at one later step | That step is unclear, blocked, or asks for something people lack | Run the audit on it. Watch three people |
| `stepMs` under 1 second | Nobody reads it | Cut the step |
| Long `stepMs`, then `exit` | Stuck | Look for a covered control or a missing condition |
| High `skip`, task done later anyway | People knew it | Make it a hint, or drop it |
| Early `exit`, task done right after | It worked | Leave it alone |
| Any `missing` | Broken target | Fix today. Run `check_anchors.py` in CI |

**Which step to cut first:** the one with the shortest `stepMs` and no `practice`. Then the one whose removal changes no later success. Change one step at a time.

With under about 100 starts, read the events one person at a time. Percentages will fool you. Report both numbers, "7 of 12", not "58%".
