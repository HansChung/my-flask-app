import SwiftUI
import WidgetKit

struct SnapshotEntry: TimelineEntry {
    let date: Date
    let snapshot: WatchSnapshot.Payload
}

struct SnapshotProvider: TimelineProvider {
    func placeholder(in context: Context) -> SnapshotEntry {
        SnapshotEntry(
            date: .now,
            snapshot: WatchSnapshot.Payload(
                doneCount: 3,
                habitCount: 5,
                nextTitle: "晚餐",
                nextTime: "18:30–20:00",
                nextSource: "Google",
                updatedAt: .now
            )
        )
    }

    func getSnapshot(in context: Context, completion: @escaping (SnapshotEntry) -> Void) {
        completion(SnapshotEntry(date: .now, snapshot: WatchSnapshot.load()))
    }

    func getTimeline(in context: Context, completion: @escaping (Timeline<SnapshotEntry>) -> Void) {
        let entry = SnapshotEntry(date: .now, snapshot: WatchSnapshot.load())
        let next = Calendar.current.date(byAdding: .minute, value: 30, to: .now) ?? .now
        completion(Timeline(entries: [entry], policy: .after(next)))
    }
}

struct ProgressWidget: Widget {
    var body: some WidgetConfiguration {
        StaticConfiguration(kind: "NichianProgress", provider: SnapshotProvider()) { entry in
            ProgressWidgetView(snapshot: entry.snapshot)
                .containerBackground(.fill.tertiary, for: .widget)
        }
        .configurationDisplayName("今日進度")
        .description("今天已完成的習慣。")
        .supportedFamilies([.accessoryCircular, .accessoryCorner])
    }
}

struct EventWidget: Widget {
    var body: some WidgetConfiguration {
        StaticConfiguration(kind: "NichianEvent", provider: SnapshotProvider()) { entry in
            EventWidgetView(snapshot: entry.snapshot)
                .containerBackground(.fill.tertiary, for: .widget)
        }
        .configurationDisplayName("下一件行程")
        .description("Google 或 Outlook 的下一件事。")
        .supportedFamilies([.accessoryRectangular, .accessoryInline, .accessoryCircular])
    }
}

struct ProgressWidgetView: View {
    @Environment(\.widgetFamily) private var family
    let snapshot: WatchSnapshot.Payload

    var body: some View {
        switch family {
        case .accessoryCorner:
            Text("\(snapshot.doneCount)/\(max(snapshot.habitCount, 0))")
                .widgetLabel {
                    ProgressView(value: snapshot.progress)
                        .tint(.orange)
                }
        default:
            Gauge(value: snapshot.progress) {
                Text("日")
            } currentValueLabel: {
                Text("\(snapshot.doneCount)")
                    .font(.caption2.weight(.semibold))
            }
            .gaugeStyle(.accessoryCircularCapacity)
            .tint(.orange)
        }
    }
}

struct EventWidgetView: View {
    @Environment(\.widgetFamily) private var family
    let snapshot: WatchSnapshot.Payload

    var body: some View {
        switch family {
        case .accessoryInline:
            Text(inlineText)
        case .accessoryCircular:
            VStack(spacing: 1) {
                Image(systemName: "calendar")
                Text(shortTime)
                    .font(.caption2.weight(.semibold))
            }
        default:
            VStack(alignment: .leading, spacing: 2) {
                Text(snapshot.nextSource.isEmpty ? "行程" : snapshot.nextSource)
                    .font(.caption2)
                    .foregroundStyle(.secondary)
                Text(snapshot.nextTitle.isEmpty ? "沒有行程" : snapshot.nextTitle)
                    .font(.headline)
                    .lineLimit(1)
                if !snapshot.nextTime.isEmpty {
                    Text(snapshot.nextTime)
                        .font(.caption2)
                        .foregroundStyle(.secondary)
                }
            }
        }
    }

    private var inlineText: String {
        if snapshot.nextTitle.isEmpty { return "日安 · 沒有行程" }
        if snapshot.nextTime.isEmpty { return snapshot.nextTitle }
        return "\(snapshot.nextTime) \(snapshot.nextTitle)"
    }

    private var shortTime: String {
        if snapshot.nextTime == "全天" { return "全天" }
        return String(snapshot.nextTime.prefix(5))
    }
}

@main
struct NichianWidgets: WidgetBundle {
    var body: some Widget {
        ProgressWidget()
        EventWidget()
    }
}
