import WidgetKit
import SwiftUI

// The "Ayah for you" widget: a random ayah of the day with its explanation, on the home screen and the lock screen.
// The app prepares the next days in advance and saves them in a shared App Group (see App/HifzWidgetPlugin.swift),
// so the ayah changes at midnight without opening the app. Tapping the widget opens the app.

let hifzAppGroup = "group.com.hifzpath.app"

struct AyahDay: Decodable {
    let date: String?        // "2026-12-02"
    let arabic: String?
    let meaning: String?     // the explanation in the chosen language (At-Tafsir Al-Muyassar in Arabic)
    let name: String?        // "Al-Fatihah · Ayah 3"
    let shortName: String?   // "Al-Fatihah 3"
}

struct AyahData: Decodable {
    let title: String?
    let rtl: Bool?
    let days: [AyahDay]?
}

struct AyahEntry: TimelineEntry {
    let date: Date
    let title: String
    let rtl: Bool
    let day: AyahDay?
}

private let sample = AyahDay(
    date: nil,
    arabic: "بِسۡمِ ٱللَّهِ ٱلرَّحۡمَٰنِ ٱلرَّحِيمِ",
    meaning: "In the name of Allah, the Entirely Merciful, the Especially Merciful",
    name: "Al-Fatihah · Ayah 1",
    shortName: "Al-Fatihah 1")

struct AyahProvider: TimelineProvider {
    private let dayFormat: DateFormatter = {
        let f = DateFormatter()
        f.calendar = Calendar(identifier: .gregorian)
        f.locale = Locale(identifier: "en_US_POSIX")
        f.dateFormat = "yyyy-MM-dd"
        return f
    }()

    func load() -> AyahData? {
        guard let raw = UserDefaults(suiteName: hifzAppGroup)?.string(forKey: "widgetData"),
              let json = raw.data(using: .utf8) else { return nil }
        return try? JSONDecoder().decode(AyahData.self, from: json)
    }

    func placeholder(in context: Context) -> AyahEntry {
        AyahEntry(date: Date(), title: "Ayah for you", rtl: false, day: sample)
    }

    func getSnapshot(in context: Context, completion: @escaping (AyahEntry) -> Void) {
        let entries = makeEntries()
        completion(entries.last(where: { $0.date <= Date() }) ?? entries.first ?? placeholder(in: context))
    }

    func getTimeline(in context: Context, completion: @escaping (Timeline<AyahEntry>) -> Void) {
        completion(Timeline(entries: makeEntries(), policy: .atEnd))
    }

    /// One entry per prepared day, starting at that day's midnight; today's starts now.
    private func makeEntries() -> [AyahEntry] {
        guard let data = load(), let days = data.days, !days.isEmpty else {
            return [AyahEntry(date: Date(), title: "Ayah for you", rtl: false, day: nil)]
        }
        let title = data.title ?? "Ayah for you"
        let rtl = data.rtl ?? false
        let startOfToday = Calendar.current.startOfDay(for: Date())
        var entries: [AyahEntry] = []
        for day in days {
            guard let s = day.date, let d = dayFormat.date(from: s) else { continue }
            if d < startOfToday { continue }
            entries.append(AyahEntry(date: d == startOfToday ? Date() : d, title: title, rtl: rtl, day: day))
        }
        if entries.isEmpty, let last = days.last {   // all prepared days are past: keep the last one until the app is opened
            entries.append(AyahEntry(date: Date(), title: title, rtl: rtl, day: last))
        }
        return entries
    }
}

struct AyahWidgetView: View {
    var entry: AyahEntry
    @Environment(\.widgetFamily) var family

    var body: some View {
        if #available(iOSApplicationExtension 16.0, *) {
            switch family {
            case .accessoryRectangular: lockScreenRectangular
            case .accessoryInline: lockScreenInline
            default: homeScreen
            }
        } else {
            homeScreen
        }
    }

    // Lock screen, under the clock (lock screen widgets exist from iOS 16)
    @available(iOSApplicationExtension 16.0, *): title, the ayah's opening words, surah and ayah
    var lockScreenRectangular: some View {
        VStack(alignment: .leading, spacing: 1) {
            Text(entry.title).font(.caption).fontWeight(.bold).widgetAccentable()
            Text(entry.day?.arabic ?? sample.arabic!)
                .font(.custom("Amiri Quran", size: 15))
                .lineLimit(1)
                .frame(maxWidth: .infinity, alignment: .trailing)
                .environment(\.layoutDirection, .rightToLeft)
            Text(entry.day?.shortName ?? "Hifz Path").font(.caption2).foregroundColor(.secondary)
        }
        .environment(\.layoutDirection, entry.rtl ? .rightToLeft : .leftToRight)
        .widgetURL(URL(string: "hifzpath://ayah"))
        .modifier(WidgetBackground(clear: true))
    }

    // Lock screen, one line above the clock (iOS 16 and later)
    @available(iOSApplicationExtension 16.0, *): "Al-Fatihah 3 · ٱلرَّحۡمَٰنِ ٱلرَّحِيمِ"
    var lockScreenInline: some View {
        Text("\(entry.day?.shortName ?? "Hifz Path") · \(entry.day?.arabic ?? "")")
            .widgetURL(URL(string: "hifzpath://ayah"))
            .modifier(WidgetBackground(clear: true))
    }

    // Home screen: title, the ayah, surah and ayah, and the explanation
    var homeScreen: some View {
        let d = entry.day
        return VStack(alignment: .leading, spacing: 4) {
            Text(entry.title)
                .font(.caption2).fontWeight(.bold).textCase(.uppercase)
                .foregroundColor(.secondary)
            Text(d?.arabic ?? sample.arabic!)
                // Amiri Quran if it was added to the widget (see ios/IPHONE.md); otherwise the system Arabic font
                .font(.custom("Amiri Quran", size: family == .systemSmall ? 17 : 22))
                .multilineTextAlignment(.center)
                .lineLimit(family == .systemLarge ? 5 : 3)
                .minimumScaleFactor(0.7)
                .frame(maxWidth: .infinity)
                .environment(\.layoutDirection, .rightToLeft)
            if let name = d?.name, !name.isEmpty {
                Text(name).font(.caption2).foregroundColor(.secondary).frame(maxWidth: .infinity)
            }
            if family != .systemSmall {
                Text(d?.meaning ?? "Open Hifz Path once to see your ayah here.")
                    .font(.footnote)
                    .lineLimit(family == .systemLarge ? 10 : 3)
            }
        }
        .environment(\.layoutDirection, entry.rtl ? .rightToLeft : .leftToRight)
        .widgetURL(URL(string: "hifzpath://ayah"))
        .modifier(WidgetBackground())
    }
}

struct WidgetBackground: ViewModifier {
    var clear = false   // lock screen widgets have no background of their own
    func body(content: Content) -> some View {
        if #available(iOSApplicationExtension 17.0, *) {
            content.containerBackground(for: .widget) { clear ? Color.clear : Color(UIColor.systemBackground) }
        } else if clear {
            content
        } else {
            content.padding().background(Color(UIColor.systemBackground))
        }
    }
}

struct HifzWidget: Widget {
    let kind = "HifzWidget"

    // Home screen sizes everywhere; lock screen widgets on iOS 16 and later
    private var families: [WidgetFamily] {
        if #available(iOSApplicationExtension 16.0, *) {
            return [.systemSmall, .systemMedium, .systemLarge, .accessoryRectangular, .accessoryInline]
        }
        return [.systemSmall, .systemMedium, .systemLarge]
    }

    var body: some WidgetConfiguration {
        StaticConfiguration(kind: kind, provider: AyahProvider()) { entry in
            AyahWidgetView(entry: entry)
        }
        .configurationDisplayName("Ayah for you")
        .description("A random ayah of the day with its explanation.")
        .supportedFamilies(families)
    }
}
