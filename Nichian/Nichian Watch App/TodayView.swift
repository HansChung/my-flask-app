import SwiftData
import SwiftUI
import WatchKit

struct TodayView: View {
    @Environment(\.modelContext) private var modelContext
    @EnvironmentObject private var calendars: CalendarStore
    @Query(sort: \Habit.sortOrder) private var habits: [Habit]

    private var doneCount: Int {
        habits.filter { $0.isDone() }.count
    }

    private var progress: Double {
        habits.isEmpty ? 0 : Double(doneCount) / Double(habits.count)
    }

    var body: some View {
        NavigationStack {
            List {
                Section {
                    progressHeader
                }

                if let next = calendars.nextUpcoming {
                    Section("下一件") {
                        EventRow(item: next)
                    }
                }

                if habits.isEmpty {
                    Text("到「習慣」新增幾件每天想做的事。")
                        .font(.footnote)
                        .foregroundStyle(.secondary)
                } else {
                    ForEach(habits) { habit in
                        Button {
                            toggle(habit)
                        } label: {
                            habitRow(habit)
                        }
                    }
                }
            }
            .navigationTitle(todayTitle)
        }
    }

    private var todayTitle: String {
        let formatter = DateFormatter()
        formatter.locale = Locale(identifier: "zh_Hant_TW")
        formatter.dateFormat = "M/d EEE"
        return formatter.string(from: .now)
    }

    private var progressHeader: some View {
        VStack(spacing: 8) {
            Gauge(value: progress) {
                Text("進度")
            } currentValueLabel: {
                Text("\(doneCount)/\(habits.count)")
                    .font(.caption2.weight(.semibold))
            }
            .gaugeStyle(.accessoryCircularCapacity)
            .tint(.orange)
            .frame(maxWidth: .infinity)

            Text(doneCount == habits.count && !habits.isEmpty ? "今天做完了" : "點一下就能打勾")
                .font(.caption2)
                .foregroundStyle(.secondary)
        }
        .padding(.vertical, 4)
        .listRowBackground(Color.clear)
    }

    private func habitRow(_ habit: Habit) -> some View {
        HStack(spacing: 8) {
            Image(systemName: habit.isDone() ? "checkmark.circle.fill" : "circle")
                .foregroundStyle(habit.isDone() ? Color.orange : Color.secondary)
                .imageScale(.large)

            VStack(alignment: .leading, spacing: 2) {
                Label(habit.title, systemImage: habit.symbolName)
                    .font(.headline)
                    .labelStyle(.titleAndIcon)
                    .strikethrough(habit.isDone(), color: .secondary)

                if habit.streak() > 0 {
                    Text("連續 \(habit.streak()) 天")
                        .font(.caption2)
                        .foregroundStyle(.secondary)
                }
            }
        }
    }

    private func toggle(_ habit: Habit) {
        if let existing = habit.completion() {
            modelContext.delete(existing)
            WKInterfaceDevice.current().play(.click)
        } else {
            modelContext.insert(HabitCompletion(dayStart: Day.start(), habit: habit))
            WKInterfaceDevice.current().play(.success)
        }
    }
}
