# Motion and touch

Load this to polish how a guide feels, or to add haptics.

## What moves, and why

Motion here has one job: show where to look next. Each row is built into the engine.

| Moment | What happens | Timing |
| --- | --- | --- |
| Open | The ring closes in on the target. The card slides 8 px from the target's side | 200 ms |
| Next step | The ring glides and changes shape. Its front edge leads, its back edge follows, so it stretches toward the target | spring, response 0.26 s front, 0.36 s back |
| Card, near | Glides beside the ring | spring, response 0.32 s, no overshoot |
| Card, over 260 px away | Fades in at its new place. It never crosses the page over what people read | 200 ms |
| New words | Slide 10 px in the reading direction, and the other way on Back. Mirrored in right-to-left | 220 ms |
| Practice worked | A green wave leaves the ring, and a tick lands on a `success` card | 520 ms, 420 ms |
| Next is blocked | The reason shakes 5 px | 260 ms |
| Close | Out of the way at once for mouse and keyboard. A picture of it fades | 120 ms |
| Scrolling | No motion of its own. The ring is glued to the target | - |

Curve for all fades: `cubic-bezier(.16, 1, .3, 1)`. Constants live in `MOTION` in `guided-tour-motion.js`.

## Rules

1. **Input never waits.** State changes first, pictures follow. A fast second press starts from wherever the ring is.
2. **Only `transform` and `opacity`.** The dim and ring are twelve small pieces that are moved and scaled, so a glide needs almost no layout: at most 5 ms in a second. Measured on 24 December 2026 in Chrome with a page of 1,500 table rows: 60 frames a second at normal speed and with the CPU slowed 6 times, on a 1280 px and a 3x 360 px screen.
3. **Less motion means a fade**, 160 ms, no travel, no wave, no shake. The system setting is always followed. `motion: false` forces it.
4. **One thing moves the eye at a time.** Add no confetti, no pulsing ring, no bouncing arrow.
5. If your own animation moves a target, let it finish. The engine measures again after each transition.

To match a product, change speed before shape: a calm tool can use 0.42 s and damping 1, a playful one 0.3 s and damping 0.75. Do not go under 0.2 s or over 0.5 s.

## Haptics

A short touch helps only when it confirms something the person did. Off by default on the web, and never the only signal.

| Beat | Web (`HAPTICS`) | iOS SwiftUI | Android Compose (ui 1.8+) | Flutter | React Native with `expo-haptics` |
| --- | --- | --- | --- | --- | --- |
| Step change by a press | 8 ms | `.selection` | `SegmentTick` | `selectionClick()` | `selectionAsync()` |
| Practice worked | 12, pause 70, 18 ms | `.success` | `Confirm` | `successNotification()` | `notificationAsync(Success)` |
| Next is blocked | 16, pause 50, 16 ms | `.warning` | `Reject` | `warningNotification()` | `notificationAsync(Warning)` |
| Save failed | 30 ms | `.error` | `Reject` | `errorNotification()` | `notificationAsync(Error)` |

```js
createTour({ haptics: () => settings.vibration, ... })   // true, or the app's own switch
```

What the web can do, checked on 24 December 2026:

- `navigator.vibrate` works in Chrome, Edge, and Samsung Internet on Android. Desktop computers have nothing to vibrate.
- Safari has never supported it, on iPhone too. Firefox on desktop removed it in version 129 ([caniuse](https://caniuse.com/mdn-api_navigator_vibrate)).
- It stays silent until the person has pressed something on the page. The engine checks this.
- A trick with a hidden `<input type="checkbox" switch>` made iPhones tick on some versions. It is reported as closed since iOS 26.5. Do not ship it.

Rules for every platform: 10 to 20 ms feels like a tick and longer feels like a buzz, and no haptic is better than a buzz ([Android guidance](https://developer.android.com/develop/ui/views/haptics/haptics-principles)). One beat per action. No beat on open, scroll, or anything that happens by itself. Use the system's named types on native, because they follow the person's settings.

## Judge it

1. Open the tour and press Next five times fast. Nothing may queue up or jump.
2. Record the screen and step through it. The card must not pass over the target.
3. Turn on Reduce Motion and walk it again.
4. Slow the CPU 4 times in DevTools. If it stutters, look for layout work in the page's own scroll or resize handlers.

The auditor reports `motion-calm`, `motion-cheap`, and `motion-smooth`. `tests/guided-tour/measure_motion.py` in the repository prints the frame table.
