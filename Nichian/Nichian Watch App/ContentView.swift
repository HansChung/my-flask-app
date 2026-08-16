import SwiftData
import SwiftUI

struct ContentView: View {
    @Environment(\.modelContext) private var modelContext
    @Query(sort: \Habit.sortOrder) private var habits: [Habit]
    @StateObject private var calendars = CalendarStore()

    var body: some View {
        TabView {
            TodayView()
                .tabItem { Label("今日", systemImage: "sun.max.fill") }
            CalendarView()
                .tabItem { Label("行程", systemImage: "calendar") }
            MoodView()
                .tabItem { Label("心情", systemImage: "heart.fill") }
            HabitsView()
                .tabItem { Label("習慣", systemImage: "list.bullet") }
        }
        .environmentObject(calendars)
        .onAppear {
            SeedData.insertDefaultsIfNeeded(context: modelContext, habits: habits)
        }
        .task {
            await calendars.requestAndLoad()
        }
        .task(id: snapshotTrigger) {
            publishFaceSnapshot()
        }
    }

    private var snapshotTrigger: String {
        let habitsKey = habits.map { "\($0.persistentModelID)|\($0.isDone())" }.joined(separator: ",")
        let next = calendars.nextUpcoming
        return habitsKey + "|" + (next?.id ?? "") + "|" + (next?.timeText ?? "")
    }

    private func publishFaceSnapshot() {
        let next = calendars.nextUpcoming
        WatchSnapshot.save(
            WatchSnapshot.Payload(
                doneCount: habits.filter { $0.isDone() }.count,
                habitCount: habits.count,
                nextTitle: next?.title ?? "",
                nextTime: next?.timeText ?? "",
                nextSource: next?.sourceLabel ?? "",
                updatedAt: .now
            )
        )
    }
}

#Preview {
    ContentView()
        .modelContainer(for: [Habit.self, HabitCompletion.self, MoodEntry.self], inMemory: true)
}
