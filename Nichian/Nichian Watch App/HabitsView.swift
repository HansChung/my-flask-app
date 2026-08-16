import SwiftData
import SwiftUI

struct HabitsView: View {
    @Environment(\.modelContext) private var modelContext
    @Query(sort: \Habit.sortOrder) private var habits: [Habit]
    @State private var isAdding = false

    var body: some View {
        NavigationStack {
            List {
                ForEach(habits) { habit in
                    Label(habit.title, systemImage: habit.symbolName)
                }
                .onDelete(perform: delete)

                Button {
                    isAdding = true
                } label: {
                    Label("新增習慣", systemImage: "plus")
                }
            }
            .navigationTitle("習慣")
            .sheet(isPresented: $isAdding) {
                AddHabitView { title, symbolName in
                    let nextOrder = (habits.map(\.sortOrder).max() ?? -1) + 1
                    modelContext.insert(Habit(title: title, symbolName: symbolName, sortOrder: nextOrder))
                    isAdding = false
                }
            }
        }
    }

    private func delete(at offsets: IndexSet) {
        for index in offsets {
            modelContext.delete(habits[index])
        }
    }
}

struct AddHabitView: View {
    @State private var title = ""
    @State private var symbolName = "star.fill"
    let onAdd: (String, String) -> Void

    private let symbols: [(name: String, label: String)] = [
        ("drop.fill", "水"),
        ("figure.run", "跑"),
        ("book.fill", "書"),
        ("moon.stars.fill", "睡"),
        ("heart.fill", "心"),
        ("leaf.fill", "葉"),
        ("cup.and.saucer.fill", "茶"),
        ("pills.fill", "藥"),
        ("brain.head.profile", "腦"),
        ("figure.flexibility", "伸"),
        ("star.fill", "星"),
        ("flame.fill", "火"),
    ]

    var body: some View {
        NavigationStack {
            Form {
                TextField("名稱", text: $title)

                Picker("圖示", selection: $symbolName) {
                    ForEach(symbols, id: \.name) { item in
                        Label(item.label, systemImage: item.name).tag(item.name)
                    }
                }

                Button("加入") {
                    let trimmed = title.trimmingCharacters(in: .whitespacesAndNewlines)
                    guard !trimmed.isEmpty else { return }
                    onAdd(trimmed, symbolName)
                }
                .disabled(title.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
            }
            .navigationTitle("新增")
        }
    }
}
