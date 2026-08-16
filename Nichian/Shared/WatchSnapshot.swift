import Foundation
import WidgetKit

enum WatchSnapshot {
    static let suiteName = "group.com.hanschung.Nichian"
    static let key = "snapshot"

    struct Payload: Codable {
        var doneCount: Int
        var habitCount: Int
        var nextTitle: String
        var nextTime: String
        var nextSource: String
        var updatedAt: Date

        var progress: Double {
            habitCount == 0 ? 0 : Double(doneCount) / Double(habitCount)
        }

        static let empty = Payload(
            doneCount: 0,
            habitCount: 0,
            nextTitle: "",
            nextTime: "",
            nextSource: "",
            updatedAt: .now
        )
    }

    static func save(_ payload: Payload) {
        guard let defaults = UserDefaults(suiteName: suiteName),
              let data = try? JSONEncoder().encode(payload) else { return }
        defaults.set(data, forKey: key)
        WidgetCenter.shared.reloadAllTimelines()
    }

    static func load() -> Payload {
        guard let data = UserDefaults(suiteName: suiteName)?.data(forKey: key),
              let payload = try? JSONDecoder().decode(Payload.self, from: data) else {
            return .empty
        }
        return payload
    }
}
