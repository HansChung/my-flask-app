import SwiftData
import SwiftUI
import WatchKit

struct MoodView: View {
    @Environment(\.modelContext) private var modelContext
    @Query(sort: \MoodEntry.createdAt, order: .reverse) private var entries: [MoodEntry]

    var body: some View {
        NavigationStack {
            List {
                Section("現在心情？") {
                    ForEach(Mood.choices, id: \.score) { choice in
                        Button {
                            log(choice.score)
                        } label: {
                            HStack {
                                Text(choice.emoji)
                                    .font(.title3)
                                Text(choice.label)
                                    .font(.headline)
                                Spacer()
                            }
                        }
                    }
                }

                if !entries.isEmpty {
                    Section("最近") {
                        ForEach(entries.prefix(8)) { entry in
                            let mood = Mood.choice(for: entry.score)
                            HStack {
                                Text(mood.emoji)
                                VStack(alignment: .leading, spacing: 2) {
                                    Text(mood.label)
                                        .font(.headline)
                                    Text(entry.createdAt, format: .dateTime.month().day().hour().minute())
                                        .font(.caption2)
                                        .foregroundStyle(.secondary)
                                }
                            }
                        }
                    }
                }
            }
            .navigationTitle("心情")
        }
    }

    private func log(_ score: Int) {
        modelContext.insert(MoodEntry(score: score))
        WKInterfaceDevice.current().play(.success)
    }
}
