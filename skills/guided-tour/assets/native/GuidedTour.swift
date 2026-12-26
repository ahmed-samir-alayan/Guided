// Guided Tour for SwiftUI 3.0.0. MIT. Made by Eng. Ahmed Samir. iOS and iPadOS 17 or later, Swift 5.9 or later.
//
// One file, no packages. The app stays usable: the dim never takes a tap.
//
//   @State private var tour = GuidedTour(steps: [
//       TourStep("add", title: "Start here", body: "Tap Add a tool.", waits: true),
//       TourStep("save", title: "Name it", body: "Then tap Save.", waits: true),
//       TourStep("row", title: "It is on the list", body: "Everyone can see it.", after: "save"),
//   ])
//
//   NavigationStack { ... Button("Add a tool") { ... }.tourTarget("add") ... }
//       .guidedTour(tour)
//
//   Button("Help") { tour.start() }                       // from the person's own tap
//   tour.done("add")                                      // where the form opens
//   let ticket = tour.begin("save"); try await save(); ticket.done()   // where the save is confirmed
//
// A sheet is its own layer: put .guidedTour(tour) on the sheet's content too.

import Observation
import SwiftUI

public struct TourStep: Identifiable, Equatable, Sendable {
    public let id: String
    let title: String
    let body: String
    /// Practice: moves on when the app calls done(), not from Next.
    let waits: Bool
    /// Shows only when this earlier practice really finished, so that it may say "saved".
    let after: String?
    /// With after: the words to show when that practice was skipped. Without it the step is left out.
    let otherwise: String?
    let isSkippable: Bool
    let gap: CGFloat
    /// Corner radius of the control. The ring adds gap to it.
    let radius: CGFloat

    public init(_ id: String, title: String, body: String, waits: Bool = false, after: String? = nil, otherwise: String? = nil,
                isSkippable: Bool = true, gap: CGFloat = 6, radius: CGFloat = 10) {
        (self.id, self.title, self.body, self.waits, self.after) = (id, title, body, waits, after)
        (self.otherwise, self.isSkippable, self.gap, self.radius) = (otherwise, isSkippable, gap, radius)
    }
}

/// Pass String(localized:) values. The defaults are English.
public struct TourWords {
    public var next = "Next", back = "Back", done = "Done", exit = "Exit guide", skip = "Skip practice"
    public var missing = "This part of the screen is not available right now."
    public var failed = "That did not work. You can try again."
    public var progress: (Int, Int) -> String = { "\($0) of \($1)" }
    public init() {}
}

public enum TourEvent: Equatable, Sendable {
    case start, step(String), practice(String), skip(String), exit(String), complete
}

@MainActor @Observable
public final class GuidedTour {
    public let steps: [TourStep]
    /// The app's own switch. The system's haptics setting always wins.
    public var hasHaptics = true
    @ObservationIgnored public var onEvent: ((TourEvent, _ sinceStep: Duration) -> Void)?

    fileprivate(set) var index: Int?
    fileprivate(set) var direction = 1
    fileprivate(set) var problem: String?
    fileprivate(set) var beat = Beat(count: 0, kind: .selection)
    fileprivate(set) var hasSkipped = false
    private var trail: [Int] = []
    private var finished: Set<String> = []
    @ObservationIgnored private var run = 0
    @ObservationIgnored private var shownAt = ContinuousClock.now

    struct Beat: Equatable { var count: Int; var kind: SensoryFeedback }

    public init(steps: [TourStep]) { self.steps = steps }

    public var step: TourStep? { index.map { steps[$0] } }
    public var isActive: Bool { index != nil }
    var needsPractice: Bool { step.map { $0.waits && !finished.contains($0.id) } ?? false }
    var canGoBack: Bool { trail.contains { $0 < (index ?? 0) } }
    var position: Int { trail.count }
    var total: Int { trail.count + ahead.count }
    var isLast: Bool { ahead.isEmpty }
    /// True for what really happened.
    var words: String { step.map { isEarned($0) ? $0.body : ($0.otherwise ?? $0.body) } ?? "" }

    private var ahead: [TourStep] {
        guard let index else { return [] }
        return steps[(index + 1)...].filter { step in
            isEarned(step) || step.otherwise != nil || (steps.firstIndex { $0.id == step.after } ?? -1) >= index
        }
    }
    private func isEarned(_ step: TourStep) -> Bool { step.after.map(finished.contains) ?? true }

    public func start(at id: String? = nil) {
        guard index == nil, !steps.isEmpty else { return }
        run += 1
        (finished, trail, hasSkipped) = ([], [], false)
        tell(.start)
        enter(steps.firstIndex { $0.id == id } ?? 0, 1)
    }
    public func next() { if let index, !needsPractice { enter(index + 1, 1) } }
    public func back() { if let last = trail.last(where: { $0 < (index ?? 0) }) { enter(last, -1) } }
    public func skip() {
        guard let index, needsPractice else { return }
        tell(.skip(steps[index].id))
        hasSkipped = true
        enter(index + 1, 1)
    }
    public func exit() {
        guard let step else { return }
        tell(.exit(step.id))
        index = nil
    }

    /// The app confirmed the result. Early is fine: a step that is already done is passed over.
    public func done(_ id: String) {
        guard let index, !finished.contains(id), let at = steps.firstIndex(where: { $0.id == id }) else { return }
        finished.insert(id)
        hasSkipped = false
        tell(.practice(id))
        guard at == index || at == index + 1 else { return }
        enter(at + 1, 1, feeling: .success)
    }

    /// Call when the work starts, and answer on the ticket. A late answer from an earlier run is ignored.
    public func begin(_ id: String) -> Ticket { problem = nil; return Ticket(tour: self, id: id, run: run) }

    @MainActor public struct Ticket {
        let tour: GuidedTour
        let id: String
        let run: Int
        private var isCurrent: Bool { tour.isActive && tour.run == run }
        public func done() { if isCurrent { tour.done(id) } }
        public func failed(_ message: String? = nil) {
            guard isCurrent, tour.step?.id == id else { return }
            tour.problem = message ?? ""
            tour.feel(.error)
        }
    }

    /// What a skipped practice would have made is not missed: go on without it.
    fileprivate func pass() {
        guard let index else { return }
        trail.removeAll { $0 == index }
        enter(index + 1, 1)
    }

    private func enter(_ start: Int, _ direction: Int, feeling: SensoryFeedback = .selection) {
        var at = start
        while at < steps.count, !(isEarned(steps[at]) || steps[at].otherwise != nil) || (direction > 0 && finished.contains(steps[at].id)) { at += 1 }
        problem = nil
        guard at < steps.count else {
            tell(.complete)
            index = nil
            return
        }
        if !trail.isEmpty { feel(feeling) }
        self.direction = direction
        trail = trail.filter { $0 < at } + [at]
        index = at
        shownAt = .now
        tell(.step(steps[at].id))
    }
    private func feel(_ kind: SensoryFeedback) { if hasHaptics { beat = Beat(count: beat.count + 1, kind: kind) } }
    private func tell(_ event: TourEvent) { onEvent?(event, .now - shownAt) }
}

// MARK: - Marking and showing

private struct TourTargets: PreferenceKey {
    static let defaultValue: [String: Anchor<CGRect>] = [:]
    static func reduce(value: inout [String: Anchor<CGRect>], nextValue: () -> [String: Anchor<CGRect>]) { value.merge(nextValue()) { old, _ in old } }
}

public extension View {
    /// Marks a control with the id of the step that points at it.
    func tourTarget(_ id: String) -> some View { anchorPreference(key: TourTargets.self, value: .bounds) { [id: $0] } }

    /// Put it on the outermost container of the screen, and again on the content of a sheet.
    func guidedTour(_ tour: GuidedTour, words: TourWords = TourWords()) -> some View {
        overlayPreferenceValue(TourTargets.self) { targets in
            GeometryReader { proxy in
                if let step = tour.step { TourLayer(tour: tour, step: step, words: words, spot: targets[step.id].map { proxy[$0] }, size: proxy.size) }
            }
        }
        .sensoryFeedback(trigger: tour.beat) { _, new in new.kind }
    }

    /// Inside a ScrollViewReader: brings each target into view, also from a lazy list. Fixed targets carry .id(stepID).
    /// For a row of a ForEach return the row's own id, as in { $0 == "row" ? tools.first : nil }. Never move one .id
    /// from row to row: SwiftUI then shows the old row's content.
    func tourScrolls(_ tour: GuidedTour, _ proxy: ScrollViewProxy, row: @escaping (String) -> AnyHashable? = { _ in nil }) -> some View {
        onChange(of: tour.step?.id) { _, id in
            guard let id else { return }
            let place = row(id) ?? AnyHashable(id)
            if UIAccessibility.isReduceMotionEnabled { proxy.scrollTo(place, anchor: .center) } else { withAnimation(TourMotion.glide) { proxy.scrollTo(place, anchor: .center) } }
        }
    }
}

enum TourMotion {
    static let glide = Animation.spring(response: 0.36, dampingFraction: 0.86) // starts again from where it is, so a quick tap never waits
    static let calm = Animation.easeOut(duration: 0.16)
}

private struct TourLayer: View {
    let tour: GuidedTour
    let step: TourStep
    let words: TourWords
    let spot: CGRect?
    let size: CGSize
    @Environment(\.accessibilityReduceMotion) private var isCalm
    @Environment(\.layoutDirection) private var direction
    @Environment(\.colorScheme) private var scheme
    @State private var cardHeight: CGFloat = 200
    @State private var isMissing = false
    @AccessibilityFocusState private var isRead: Bool

    private var ring: CGRect? {
        guard let spot, spot.width > 0, spot.height > 0 else { return nil }
        let seen = spot.insetBy(dx: -step.gap, dy: -step.gap).intersection(CGRect(origin: .zero, size: size).insetBy(dx: 3, dy: -40))
        return seen.isNull ? nil : seen
    }
    /// The larger free side takes the card. A very tall target leaves no side: then the card rests on the lower edge.
    private var place: (y: CGFloat, room: CGFloat) {
        guard let ring else { return (size.height - cardHeight - 12, size.height * 0.5) }
        let (above, below) = (ring.minY - 12, size.height - ring.maxY - 12)
        let room = max(above, below) - 12
        if room < 150 { return (size.height - min(cardHeight, size.height * 0.5) - 12, size.height * 0.5) }
        return below >= above ? (ring.maxY + 12, room) : (ring.minY - 12 - min(cardHeight, room), room)
    }
    private var width: CGFloat { min(400, size.width - 24) }
    private var leading: CGFloat {
        guard let ring else { return 12 }
        let wish = direction == .rightToLeft ? size.width - ring.maxX : ring.minX // offsets already run from the leading side
        return min(max(12, wish), max(12, size.width - width - 12))
    }

    var body: some View {
        ZStack(alignment: .topLeading) {
            if let ring {
                Group {
                    Spot(rect: ring, radius: step.radius + step.gap)
                        .fill(.black.opacity(scheme == .dark ? 0.6 : 0.42), style: FillStyle(eoFill: true))
                    Spot(rect: ring, radius: step.radius + step.gap, isLine: true)
                        .stroke(.orange, lineWidth: 2.5)
                }
                .id(isCalm ? step.id : "") // calm: a new picture that fades in, no travel
                .transition(.opacity)
                .allowsHitTesting(false)
                .accessibilityHidden(true)
            }
            card
                .frame(width: width)
                .frame(maxHeight: place.room, alignment: .top)
                .fixedSize(horizontal: false, vertical: true)
                .onGeometryChange(for: CGFloat.self) { $0.size.height } action: { cardHeight = $0 }
                .offset(x: leading, y: place.y)
        }
        .animation(isCalm ? TourMotion.calm : TourMotion.glide, value: step.id)
        .task(id: "\(step.id)|\(spot == nil)") { await look() }
        .task(id: step.id) {
            try? await Task.sleep(for: .milliseconds(250)) // after the scroll and the glide have started
            isRead = true
        }
    }

    /// Give a control that is still loading 4 seconds, then offer a way on.
    private func look() async {
        isMissing = false
        guard spot == nil else { return }
        try? await Task.sleep(for: .seconds(tour.hasSkipped ? 1 : 4))
        guard !Task.isCancelled else { return }
        if tour.hasSkipped { tour.pass() } else { isMissing = true }
    }

    private var card: some View {
        VStack(alignment: .leading, spacing: 0) {
            ProgressView(value: Double(tour.position), total: Double(max(tour.total, 1)))
                .tint(.orange)
                .padding(.horizontal, -20) // edge to edge
                .accessibilityHidden(true)
            HStack {
                Text(words.progress(tour.position, tour.total)).font(.footnote.monospacedDigit()).foregroundStyle(.primary.opacity(0.72))
                Spacer()
                Button(words.exit) { tour.exit() }
                    .font(.footnote.weight(.semibold))
                    .buttonStyle(QuietButton())
                    .keyboardShortcut(.cancelAction)
            }
            ViewThatFits(in: .vertical) {
                text
                ScrollView { text }
            }
            .id(step.id)
            .transition(isCalm ? .opacity : .asymmetric(insertion: .opacity.combined(with: .offset(x: 14 * CGFloat(tour.direction))), removal: .identity))
            actions.padding(.top, 14)
        }
        .padding(.horizontal, 18)
        .padding(.bottom, 14)
        .background(Color(uiColor: .secondarySystemGroupedBackground)) // one step above a dark screen
        .clipShape(.rect(cornerRadius: 18, style: .continuous))
        .overlay { RoundedRectangle(cornerRadius: 18, style: .continuous).strokeBorder(.separator) }
        .compositingGroup()
        .shadow(color: .black.opacity(0.28), radius: 22, y: 12)
        .accessibilityElement(children: .contain)
        .accessibilityAction(.escape) { tour.exit() }
    }

    private var text: some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(step.title).font(.headline).accessibilityAddTraits(.isHeader).accessibilityFocused($isRead)
            Text(tour.words).font(.subheadline)
            if isMissing || tour.problem != nil {
                Text(isMissing ? words.missing : (tour.problem?.isEmpty == false ? tour.problem! : words.failed))
                    .font(.subheadline.weight(.semibold))
                    .foregroundStyle(.red)
                    .padding(.top, 4)
            }
        }
        .fixedSize(horizontal: false, vertical: true)
        .frame(maxWidth: .infinity, alignment: .leading)
    }

    @ViewBuilder private var actions: some View {
        HStack(spacing: 12) {
            if tour.canGoBack { Button(words.back) { tour.back() }.buttonStyle(QuietButton()) }
            Spacer(minLength: 0)
            if tour.needsPractice && !isMissing {
                if step.isSkippable { Button(words.skip) { tour.skip() }.buttonStyle(QuietButton()) }
            } else {
                Button { if tour.needsPractice { tour.skip() } else { tour.next() } } label: {
                    Text(tour.isLast ? words.done : words.next).frame(minWidth: 64, minHeight: 32)
                }
                .buttonStyle(.borderedProminent)
                .keyboardShortcut(.defaultAction)
            }
        }
        .font(.subheadline.weight(.semibold))
    }
}

/// Looks like a word, presses like a button: 44 points at least.
private struct QuietButton: ButtonStyle {
    func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .foregroundStyle(.primary.opacity(configuration.isPressed ? 0.4 : 0.72))
            .frame(minWidth: 44, minHeight: 44)
            .contentShape(.rect)
    }
}

/// Everything but a rounded hole, or its outline. The rectangle animates, so the ring glides and reshapes.
private struct Spot: Shape {
    var rect: CGRect
    var radius: CGFloat
    var isLine = false
    var layoutDirectionBehavior: LayoutDirectionBehavior { .fixed } // the rectangle is measured on screen, so never mirror it
    var animatableData: AnimatablePair<CGRect.AnimatableData, CGFloat> {
        get { AnimatablePair(rect.animatableData, radius) }
        set { rect.animatableData = newValue.first; radius = newValue.second }
    }
    func path(in bounds: CGRect) -> Path {
        var path = Path()
        if !isLine { path.addRect(bounds.insetBy(dx: -400, dy: -400)) } // under the bars and past the edges
        path.addRoundedRect(in: rect, cornerSize: CGSize(width: min(radius, rect.width / 2), height: min(radius, rect.height / 2)), style: .continuous)
        return path
    }
}
