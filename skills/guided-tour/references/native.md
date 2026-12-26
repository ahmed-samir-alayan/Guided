# Native apps

Load this for SwiftUI, Flutter, Compose, React Native, or desktop apps. The survey, engine, and auditor are for the web. The pattern table, the stop table, the gotchas, and the report stay the same.

| Stack | Start from | State of the part |
| --- | --- | --- |
| **SwiftUI**, iOS 17+ | `assets/native/GuidedTour.swift` | Built with Xcode 26.6 in Swift 6 mode. 5 interface tests pass on an iPhone simulator, one of them Apple's accessibility audit |
| **Flutter** 3 | `assets/native/guided_tour.dart` | 9 widget tests pass on Flutter 3.44. Looked at in an iPhone simulator |
| **Compose** | Guidance below | Not run |
| **React Native** | Guidance below | Not run |

**One tip on one control?** On iOS use TipKit, on Android the rich tooltip. They remember, limit how often they show, and look right. The templates are for a tour with practice.

## SwiftUI

1. Copy the file. Keep one `GuidedTour` in `@State` on the screen that owns the task.
2. `.tourTarget("id")` on each control, with the id of its step. `.guidedTour(tour)` on the outermost container, and again on the content of a sheet.
3. In a scroll view add `.tourScrolls(tour, proxy)` inside a `ScrollViewReader`. For a list row return the row's own id: `{ $0 == "row" ? items.first?.id : nil }`. Never move one `.id("row")` from row to row, because SwiftUI then shows the old row's content.
4. Where the app opens the form: `tour.done("open")`. Around a save: `let ticket = tour.begin("save")`, then `ticket.done()` or `ticket.failed("…")`. A ticket from before a restart does nothing.
5. Words come from `String(localized:)`, and the button words go in `TourWords`.

It has: dim that lets touches through, a ring that glides on a spring, Reduce Motion, right to left, Dynamic Type, VoiceOver focus on each step, the two-finger Z to leave, `sensoryFeedback`, and Escape on a keyboard.

TipKit for a hint:

```swift
struct ExportTip: Tip {
    var title: Text { Text("Take the list with you") }
    var message: Text? { Text("Export makes a file for your spreadsheet.") }
    var options: [any TipOption] { Tips.MaxDisplayCount(3) }
}
// once at launch:  try? Tips.configure([.displayFrequency(.daily)])
// on the control:  .popoverTip(ExportTip())
// after use:       ExportTip().invalidate(reason: .actionPerformed)
```

Use `Tips.showAllTipsForTesting()` in debug builds only. `TipGroup` (iOS 18) shows several in order.

## Flutter

1. Copy the file. Put `GuidedTourScope(controller: tour, child: Scaffold(...))` around the screen, and around the content of a dialog.
2. `TourTarget(id: 'save', child: …)` around each control.
3. A row that a lazy `ListView` has not built yet has no place on screen. Give that step `reveal: () => scroll.animateTo(…)`.
4. `tour.done('open')`, and `final ticket = tour.begin('save')` around the save, then `ticket.done()` or `ticket.failed()`.
5. Pass `TourWords` from the app's localizations, and call `tour.dispose()` with the screen.

It has: taps through the dim, a spring glide, `disableAnimations`, `Directionality`, text scaling, announcements, `HapticFeedback`, and Escape and system Back that close the guide and not the screen. It draws no frames while nothing moves.

## Compose (from the official documentation, not run)

- **Hint:** `TooltipBox` with `RichTooltip` and `rememberTooltipState(isPersistent = true)`. Show it with `scope.launch { state.show() }`. Without `isPersistent` it closes after a moment.
- **Tour:** collect bounds with `Modifier.onGloballyPositioned { it.boundsInRoot() }` into a map, and draw one overlay at the root. Draw the dim in `drawWithContent` on an offscreen layer, and cut the hole with `BlendMode.Clear`. Give the overlay no pointer input, so that touches reach the app.
- Move the ring with `animateRectAsState(spring(dampingRatio = 0.86f, stiffness = 300f))`. When the system's animator scale is 0, jump.
- Bring targets in with `BringIntoViewRequester`. In a `LazyColumn` use `animateScrollToItem` first.
- Haptics: `LocalHapticFeedback.current.performHapticFeedback(HapticFeedbackType.Confirm)`, `Reject`, or `SegmentTick`. These need Compose UI 1.8.
- TalkBack: `Modifier.semantics { liveRegion = LiveRegionMode.Polite; paneTitle = title }` on the card. `BackHandler` closes the guide.

## React Native (from the official documentation, not run)

- Look for a library in `package.json` first. `react-native-spotlight-tour` 4.0.0 was the current release of its package on 24 December 2026. Adding it needs the user's yes.
- Without one: `ref.measureInWindow` for each target, an overlay `View` with `pointerEvents="box-none"`, and four dim views around the hole with `pointerEvents="none"`.
- Do not put the overlay in `Modal`: it blocks the app behind it, and practice needs the app.
- Animate `transform` with `useNativeDriver: true` or Reanimated. Read `AccessibilityInfo.isReduceMotionEnabled()` and follow its change event.
- Screen readers: `AccessibilityInfo.setAccessibilityFocus` on the card title, `accessibilityLiveRegion="polite"` on Android. Never set `accessibilityViewIsModal`, because the target is outside the card.
- `I18nManager.isRTL` for left and right. `BackHandler` closes the guide.
- Haptics: `expo-haptics`. It does nothing in Low Power Mode, so it is never the only signal.

## Desktop

Use the toolkit's popover or teaching tip, such as TipKit on macOS 14 and `TeachingTip` in WinUI. Keep the menu bar and shortcuts working. Test with more than one window and at 150% scale.

## Check on a device or simulator

| Try | Expect |
| --- | --- |
| The whole task by touch | Touches reach the control under the dim |
| Save fails, then works. Leave during a slow save and start again | As on the web |
| Skip | No step says "saved" |
| The longest language, the largest text, right to left | Nothing cut, the control still free |
| VoiceOver or TalkBack | The title is read on each step. The control can be reached. There is a way out |
| Reduce Motion | A fade |
| Rotate, split view, open keyboard | Ring and card follow |
| System Back or swipe back | The guide closes first |

`XCUIApplication.performAccessibilityAudit()` found a hit area that was too small in our own template. Put it in the app's tests.
