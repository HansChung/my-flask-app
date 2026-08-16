import SwiftData
import SwiftUI

struct ContentView: View {
    @Environment(\.modelContext) private var modelContext
    @Query(sort: \Habit.sortOrder) private var habits: [Habit]

    var body: some View {
        TabView {
            TodayView()
                .tabItem { Label("今日", systemImage: "sun.max.fill") }
            MoodView()
                .tabItem { Label("心情", systemImage: "heart.fill") }
            HabitsView()
                .tabItem { Label("習慣", systemImage: "list.bullet") }
        }
        .onAppear {
            SeedData.insertDefaultsIfNeeded(context: modelContext, habits: habits)
        }
    }
}

#Preview {
    ContentView()
        .modelContainer(for: [Habit.self, HabitCompletion.self, MoodEntry.self], inMemory: true)
}
