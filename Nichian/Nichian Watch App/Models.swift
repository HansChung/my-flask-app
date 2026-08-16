import Foundation
import SwiftData

@Model
final class Habit {
    var id: UUID
    var title: String
    var symbolName: String
    var sortOrder: Int
    var createdAt: Date
    @Relationship(deleteRule: .cascade, inverse: \HabitCompletion.habit)
    var completions: [HabitCompletion]

    init(title: String, symbolName: String, sortOrder: Int) {
        self.id = UUID()
        self.title = title
        self.symbolName = symbolName
        self.sortOrder = sortOrder
        self.createdAt = .now
        self.completions = []
    }

    func isDone(on day: Date = .now) -> Bool {
        completion(on: day) != nil
    }

    func completion(on day: Date = .now) -> HabitCompletion? {
        completions.first { Calendar.current.isDate($0.dayStart, inSameDayAs: day) }
    }

    func streak(on day: Date = .now) -> Int {
        let calendar = Calendar.current
        var cursor = Day.start(of: day)
        if !isDone(on: cursor) {
            guard let yesterday = calendar.date(byAdding: .day, value: -1, to: cursor) else { return 0 }
            cursor = yesterday
        }

        var count = 0
        while isDone(on: cursor) {
            count += 1
            guard let previous = calendar.date(byAdding: .day, value: -1, to: cursor) else { break }
            cursor = previous
        }
        return count
    }
}

@Model
final class HabitCompletion {
    var id: UUID
    var dayStart: Date
    var completedAt: Date
    var habit: Habit?

    init(dayStart: Date, habit: Habit) {
        self.id = UUID()
        self.dayStart = dayStart
        self.completedAt = .now
        self.habit = habit
    }
}

@Model
final class MoodEntry {
    var id: UUID
    var createdAt: Date
    var score: Int
    var note: String

    init(score: Int, note: String = "") {
        self.id = UUID()
        self.createdAt = .now
        self.score = score
        self.note = note
    }
}

enum Day {
    static func start(of date: Date = .now) -> Date {
        Calendar.current.startOfDay(for: date)
    }
}

@MainActor
enum SeedData {
    static func insertDefaultsIfNeeded(context: ModelContext, habits: [Habit]) {
        guard habits.isEmpty else { return }

        let defaults: [(String, String)] = [
            ("喝水", "drop.fill"),
            ("伸展", "figure.flexibility"),
            ("運動", "figure.run"),
            ("閱讀", "book.fill"),
            ("早睡", "moon.stars.fill"),
        ]

        for (index, item) in defaults.enumerated() {
            context.insert(Habit(title: item.0, symbolName: item.1, sortOrder: index))
        }
    }
}

enum Mood {
    static let choices: [(score: Int, emoji: String, label: String)] = [
        (1, "😢", "很難"),
        (2, "😕", "普通"),
        (3, "😐", "還好"),
        (4, "🙂", "不錯"),
        (5, "😄", "很好"),
    ]

    static func choice(for score: Int) -> (score: Int, emoji: String, label: String) {
        choices.first { $0.score == score } ?? (score, "😐", "還好")
    }
}
