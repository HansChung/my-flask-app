import SwiftUI

struct CalendarView: View {
    @EnvironmentObject private var calendars: CalendarStore
    @State private var filter = "全部"

    private var filters: [String] {
        var items = ["全部"]
        let labels = Set(calendars.events.map(\.sourceLabel))
        if labels.contains("Google") { items.append("Google") }
        if labels.contains("Outlook") { items.append("Outlook") }
        return items
    }

    private var filtered: [CalendarItem] {
        if filter == "全部" { return calendars.events }
        return calendars.events.filter { $0.sourceLabel == filter }
    }

    var body: some View {
        NavigationStack {
            List {
                switch calendars.access {
                case .unknown:
                    Text("正在讀取行事曆…")
                        .foregroundStyle(.secondary)
                case .denied:
                    deniedSection
                case .granted:
                    if filters.count > 1 {
                        Picker("來源", selection: $filter) {
                            ForEach(filters, id: \.self) { Text($0).tag($0) }
                        }
                    }
                    agenda
                }
            }
            .navigationTitle("行程")
            .task { await calendars.requestAndLoad() }
            .onAppear { calendars.load() }
        }
    }

    @ViewBuilder
    private var agenda: some View {
        if filtered.isEmpty {
            Text("這三天沒有行程。先在 iPhone 加入 Google 與 Outlook 帳號，兩邊就會出現在這裡。")
                .font(.footnote)
                .foregroundStyle(.secondary)
        } else {
            ForEach(dayGroups, id: \.day) { group in
                Section(dayTitle(group.day)) {
                    ForEach(group.items) { item in
                        EventRow(item: item)
                    }
                }
            }
        }
    }

    private var deniedSection: some View {
        Text("請在 iPhone「設定 → 隱私權與安全性 → 行事曆」允許日安，並在「設定 → 行事曆 → 行事曆帳號」加入 Google 與 Outlook。")
            .font(.footnote)
            .foregroundStyle(.secondary)
    }

    private var dayGroups: [(day: Date, items: [CalendarItem])] {
        let grouped = Dictionary(grouping: filtered) { Day.start(of: $0.start) }
        return grouped.keys.sorted().map { day in
            (day, grouped[day] ?? [])
        }
    }

    private func dayTitle(_ day: Date) -> String {
        if Calendar.current.isDateInToday(day) { return "今天" }
        if Calendar.current.isDateInTomorrow(day) { return "明天" }
        let formatter = DateFormatter()
        formatter.locale = Locale(identifier: "zh_Hant_TW")
        formatter.dateFormat = "M/d EEE"
        return formatter.string(from: day)
    }
}

struct EventRow: View {
    let item: CalendarItem

    var body: some View {
        VStack(alignment: .leading, spacing: 2) {
            HStack {
                Text(item.sourceLabel)
                    .font(.caption2.weight(.semibold))
                    .foregroundStyle(tint)
                Spacer()
                Text(item.timeText)
                    .font(.caption2)
                    .foregroundStyle(.secondary)
            }
            Text(item.title)
                .font(.headline)
            if !item.calendarName.isEmpty {
                Text(item.calendarName)
                    .font(.caption2)
                    .foregroundStyle(.secondary)
            }
        }
    }

    private var tint: Color {
        switch item.sourceLabel {
        case "Google": return .blue
        case "Outlook": return .indigo
        default: return .orange
        }
    }
}
