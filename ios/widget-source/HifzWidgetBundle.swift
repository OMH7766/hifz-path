import WidgetKit
import SwiftUI

// Lists the widgets in the extension. Newer Xcode templates also add a Control Center widget
// (HifzWidgetControl.swift, iOS 18 only) and a Live Activity: delete those files, they are not used.
@main
struct HifzWidgetBundle: WidgetBundle {
    var body: some Widget {
        HifzWidget()
    }
}
