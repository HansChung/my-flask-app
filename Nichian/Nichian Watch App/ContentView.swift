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
    }
}

#Preview {
    ContentView()
        .modelContainer(for: [Habit.self, HabitCompletion.self, MoodEntry.self], inMemory: true)
}
