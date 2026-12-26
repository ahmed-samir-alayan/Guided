import SwiftUI

/// A small screen for the tests. Launch arguments: -rtl, -dark, -late (an old save answers after a restart).
@main
struct TourTryApp: App {
    var body: some Scene {
        WindowGroup {
            Shed().environment(\.layoutDirection, CommandLine.arguments.contains("-rtl") ? .rightToLeft : .leftToRight)
                .preferredColorScheme(CommandLine.arguments.contains("-dark") ? .dark : nil)
        }
    }
}

struct Shed: View {
    @State private var tour = GuidedTour(steps: [
        TourStep("add", title: "Start here", body: "Tap Add a tool.", waits: true),
        TourStep("save", title: "Name the tool", body: "Type a name. Then tap Save tool.", waits: true),
        TourStep("row", title: "It is on the list", body: "Everyone can see your tool now.", after: "save"),
        TourStep("export", title: "Take the list with you", body: "Export makes a file for your spreadsheet."),
    ])
    @State private var tools = ["Hammer", "Ladder"]
    @State private var isOpen = false
    @State private var name = ""
    @State private var taps = 0

    var body: some View {
        NavigationStack {
            ScrollViewReader { proxy in
                ScrollView {
                    LazyVStack(alignment: .leading, spacing: 16) {
                        Button("Add a tool") { isOpen = true; tour.done("add") }
                            .buttonStyle(.bordered).controlSize(.large).tourTarget("add").id("add")
                        if isOpen {
                            VStack(alignment: .leading, spacing: 12) {
                                TextField("Name", text: $name).textFieldStyle(.roundedBorder).submitLabel(.done)
                                Button("Save tool") { save() }.buttonStyle(.borderedProminent).controlSize(.large)
                            }
                            .padding().background(.quinary, in: .rect(cornerRadius: 14)).tourTarget("save").id("save")
                        }
                        ForEach(Array(tools.enumerated()), id: \.element) { index, tool in
                            Text(tool).font(.title3).padding(.vertical, 8).frame(maxWidth: .infinity, alignment: .leading)
                                .tourTarget(index == 0 ? "row" : tool)
                        }
                        ForEach(0..<30) { Text("Older note \($0)").foregroundStyle(.secondary).padding(.vertical, 6) }
                        Button("Export") { taps += 1 }.buttonStyle(.bordered).controlSize(.large).tourTarget("export").id("export")
                        Color.clear.frame(height: 300)
                    }
                    .padding(20)
                }
                .tourScrolls(tour, proxy) { $0 == "row" ? tools.first : nil }
            }
            .navigationTitle("Shed")
            .toolbar { Button("Help", systemImage: "questionmark.circle") { tour.start() } }
        }
        .guidedTour(tour)
    }

    private func save() {
        let ticket = tour.begin("save")
        let isLate = CommandLine.arguments.contains("-late")
        Task {
            try? await Task.sleep(for: .milliseconds(isLate ? 2500 : 200))
            guard !name.isEmpty else { ticket.failed("Give the tool a name first."); return }
            withAnimation { tools.insert(name, at: 0); isOpen = false }
            ticket.done()
        }
    }
}
