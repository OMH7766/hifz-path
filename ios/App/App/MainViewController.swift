import UIKit
import Capacitor

/// The app's web view. Registers the widget plugin and shows the "Ayah for you" card when the widget is tapped.
class MainViewController: CAPBridgeViewController {
    private static weak var current: MainViewController?
    private static var pendingAyah = false   // a widget tap that arrived before the web view was ready

    /// Called by the AppDelegate when the app is opened from the widget (hifzpath://ayah).
    static func requestAyah() {
        if let vc = current { vc.showAyah(after: 0.3) } else { pendingAyah = true }
    }

    override open func capacitorDidLoad() {
        bridge?.registerPluginInstance(HifzWidgetPlugin())
        MainViewController.current = self
        if MainViewController.pendingAyah {
            MainViewController.pendingAyah = false
            showAyah(after: 2.5)   // first launch: give the web app time to start
        }
    }

    private func showAyah(after delay: Double) {
        DispatchQueue.main.asyncAfter(deadline: .now() + delay) { [weak self] in
            self?.bridge?.webView?.evaluateJavaScript("window.openWidgetAyah && window.openWidgetAyah()", completionHandler: nil)
        }
    }
}
