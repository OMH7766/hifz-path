import Foundation
import Capacitor
import WidgetKit

/// Receives the "Ayah for you" from the web app (window.Capacitor.Plugins.HifzWidget.update({data}))
/// and stores it where the home-screen widget can read it (a shared App Group), then refreshes the widget.
@objc(HifzWidgetPlugin)
public class HifzWidgetPlugin: CAPPlugin, CAPBridgedPlugin {
    public let identifier = "HifzWidgetPlugin"
    public let jsName = "HifzWidget"
    public let pluginMethods: [CAPPluginMethod] = [
        CAPPluginMethod(name: "update", returnType: CAPPluginReturnPromise)
    ]

    static let appGroup = "group.com.hifzpath.app"
    static let key = "widgetData"

    @objc func update(_ call: CAPPluginCall) {
        guard let data = call.getString("data") else {
            call.reject("data is required")
            return
        }
        UserDefaults(suiteName: HifzWidgetPlugin.appGroup)?.set(data, forKey: HifzWidgetPlugin.key)
        if #available(iOS 14.0, *) {
            WidgetCenter.shared.reloadAllTimelines()
        }
        call.resolve()
    }
}
