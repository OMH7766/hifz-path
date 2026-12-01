import WidgetKit
import SwiftUI

// The "Ayah for you" home-screen widget: one ayah, why it was chosen, and its meaning.
// The app saves the ayah in a shared App Group (see App/HifzWidgetPlugin.swift); tapping the widget opens the app.

let hifzAppGroup = "group.com.hifzpath.app"

struct AyahData: Decodable {
    let title: String?
    let reason: String?
    let arabic: String?
    let name: String?
    let meaning: String?
    let rtl: Bool?
}

struct AyahEntry: TimelineEntry {
    let date: Date
    let data: AyahData?
}

struct AyahProvider: TimelineProvider {
    func load() -> AyahData? {
        guard let raw = UserDefaults(suiteName: hifzAppGroup)?.string(forKey: "widgetData"),
              let json = raw.data(using: .utf8) else { return nil }
        return try? JSONDecoder().decode(AyahData.self, from: json)
    }

    func placeholder(in context: Context) -> AyahEntry {
        AyahEntry(date: Date(), data: AyahData(
            title: "Ayah for you",
            reason: "Next on your path. Start the lesson to learn it.",
            arabic: "بِسۡمِ ٱللَّهِ ٱلرَّحۡمَٰنِ ٱلرَّحِيمِ",
            name: "Al-Fatihah · Ayah 1",
            meaning: "In the name of Allah, the Entirely Merciful, the Especially Merciful",
            rtl: false))
    }

    func getSnapshot(in context: Context, completion: @escaping (AyahEntry) -> Void) {
        completion(load().map { AyahEntry(date: Date(), data: $0) } ?? placeholder(in: context))
    }

    func getTimeline(in context: Context, completion: @escaping (Timeline<AyahEntry>) -> Void) {
        // The app refreshes the widget whenever the ayah changes; this is only a safety refresh.
        let entry = AyahEntry(date: Date(), data: load())
        completion(Timeline(entries: [entry], policy: .after(Date().addingTimeInterval(6 * 3600))))
    }
}

private let gold = Color(UIColor { $0.userInterfaceStyle == .dark
    ? UIColor(red: 0.90, green: 0.71, blue: 0.36, alpha: 1)
    : UIColor(red: 0.69, green: 0.48, blue: 0.07, alpha: 1) })

struct AyahWidgetView: View {
    var entry: AyahEntry
    @Environment(\.widgetFamily) var family

    var body: some View {
        let d = entry.data
        VStack(alignment: .leading, spacing: 4) {
            Text(d?.title ?? "Ayah for you")
                .font(.caption2).fontWeight(.bold).textCase(.uppercase)
                .foregroundColor(.secondary)
            if let reason = d?.reason, !reason.isEmpty, family != .systemSmall {
                Text(reason).font(.caption).fontWeight(.semibold).foregroundColor(gold).lineLimit(2)
            }
            Text(d?.arabic ?? "بِسۡمِ ٱللَّهِ ٱلرَّحۡمَٰنِ ٱلرَّحِيمِ")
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
                    .lineLimit(family == .systemLarge ? 8 : 2)
            }
        }
        .environment(\.layoutDirection, (d?.rtl ?? false) ? .rightToLeft : .leftToRight)
        .widgetURL(URL(string: "hifzpath://ayah"))
        .modifier(WidgetBackground())
    }
}

struct WidgetBackground: ViewModifier {
    func body(content: Content) -> some View {
        if #available(iOSApplicationExtension 17.0, *) {
            content.containerBackground(for: .widget) { Color(UIColor.systemBackground) }
        } else {
            content.padding().background(Color(UIColor.systemBackground))
        }
    }
}

struct HifzWidget: Widget {
    let kind = "HifzWidget"

    var body: some WidgetConfiguration {
        StaticConfiguration(kind: kind, provider: AyahProvider()) { entry in
            AyahWidgetView(entry: entry)
        }
        .configurationDisplayName("Ayah for you")
        .description("A daily ayah to memorize, with why it was chosen and its meaning.")
        .supportedFamilies([.systemSmall, .systemMedium, .systemLarge])
    }
}
