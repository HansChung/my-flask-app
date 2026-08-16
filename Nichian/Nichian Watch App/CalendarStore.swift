import Combine
import EventKit
import Foundation

struct CalendarItem: Identifiable {
    let id: String
    let title: String
    let start: Date
    let end: Date
    let isAllDay: Bool
    let calendarName: String
    let sourceLabel: String

    var timeText: String {
        if isAllDay { return "全天" }
        let formatter = DateFormatter()
        formatter.locale = Locale(identifier: "zh_Hant_TW")
        formatter.dateFormat = "HH:mm"
        return "\(formatter.string(from: start))–\(formatter.string(from: end))"
    }

    static func sourceLabel(for calendar: EKCalendar) -> String {
        let blob = "\(calendar.source.title) \(calendar.title)".lowercased()
        if calendar.source.sourceType == .exchange
            || blob.contains("outlook")
            || blob.contains("hotmail")
            || blob.contains("live.com")
            || blob.contains("office")
            || blob.contains("microsoft") {
            return "Outlook"
        }
        if blob.contains("google") || blob.contains("gmail") {
            return "Google"
        }
        return calendar.source.title
    }
}

@MainActor
final class CalendarStore: ObservableObject {
    enum Access {
        case unknown
        case granted
        case denied
    }

    private let store = EKEventStore()

    @Published var events: [CalendarItem] = []
    @Published var access: Access = .unknown

    var nextUpcoming: CalendarItem? {
        let now = Date.now
        return events.first { $0.end > now }
    }

    func requestAndLoad() async {
        let status = EKEventStore.authorizationStatus(for: .event)
        switch status {
        case .fullAccess, .authorized:
            access = .granted
            load()
        case .denied, .restricted, .writeOnly:
            access = .denied
        case .notDetermined:
            do {
                let granted = try await store.requestFullAccessToEvents()
                access = granted ? .granted : .denied
                if granted { load() }
            } catch {
                access = .denied
            }
        @unknown default:
            access = .denied
        }
    }

    func load() {
        guard access == .granted else { return }
        let start = Day.start()
        guard let end = Calendar.current.date(byAdding: .day, value: 3, to: start) else { return }
        let predicate = store.predicateForEvents(withStart: start, end: end, calendars: nil)
        events = store.events(matching: predicate)
            .sorted { $0.startDate < $1.startDate }
            .map { event in
                CalendarItem(
                    id: event.calendarItemIdentifier,
                    title: event.title ?? "無標題",
                    start: event.startDate,
                    end: event.endDate,
                    isAllDay: event.isAllDay,
                    calendarName: event.calendar.title,
                    sourceLabel: CalendarItem.sourceLabel(for: event.calendar)
                )
            }
    }
}
