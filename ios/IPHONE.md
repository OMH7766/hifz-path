# Hifz Path on your iPhone (with the home-screen widget)

These steps build the iPhone app on your Mac and put it on your own iPhone. Allow about 45 minutes the first time,
most of it installing Xcode.

> **Free Apple ID or paid developer account?**
> With a free Apple ID the app runs on your iPhone for 7 days at a time (then you run it from Xcode again).
> The widget appears, but it can only show "Open Hifz Path once to see your ayah here", because passing the ayah
> from the app to the widget needs **App Groups**, which Apple only allows on the paid account ($99/year).
> Everything else in the app works on a free account.

## 1. Install the tools (once)

1. **Xcode**: install it from the Mac App Store (free, large download). Open it once and accept the licence.
2. **Node.js**: download the "LTS" installer from https://nodejs.org and install it.
3. **CocoaPods**: open the **Terminal** app and run:
   ```
   sudo gem install cocoapods
   ```
   (Type your Mac password when asked; nothing shows while you type.)

## 2. Get the code

In Terminal:
```
cd ~/Documents
git clone https://github.com/OMH7766/hifz-path.git
cd hifz-path
npm install
npx cap sync ios
```
Then open the project in Xcode:
```
open ios/App/App.xcworkspace
```
Always open **App.xcworkspace** (white icon), not App.xcodeproj.

## 3. Sign the app with your Apple ID

1. In Xcode's left sidebar click **App** (the blue icon at the top), then under TARGETS click **App**.
2. Open the **Signing & Capabilities** tab.
3. Tick **Automatically manage signing**. Under **Team**, choose your name (or **Add an Account…** and sign in
   with your Apple ID).
4. If Xcode says the bundle identifier `com.hifzpath.app` is not available, change it to something unique, for
   example `com.yourname.hifzpath`.

## 4. Add the widget

1. Menu **File → New → Target…**, choose **Widget Extension**, click **Next**.
2. Product Name: **HifzWidget**. **Untick** "Include Live Activity" and **untick** "Include Configuration App
   Intent". Click **Finish**. If Xcode asks to "Activate HifzWidgetExtension scheme", click **Cancel**.
3. Replace the widget code Xcode generated with the Hifz Path widget. In Terminal (from the `hifz-path` folder):
   ```
   cp ios/widget-source/HifzWidget.swift ios/App/HifzWidget/HifzWidget.swift
   cp ios/widget-source/HifzWidgetBundle.swift ios/App/HifzWidget/HifzWidgetBundle.swift
   ```
   Then in Xcode's sidebar, open the **HifzWidget** folder and delete any of these extra sample files Xcode
   created (right-click → **Delete** → **Move to Trash**): **HifzWidgetControl.swift**, **AppIntent.swift**,
   **HifzWidgetLiveActivity.swift**. They need iOS 18 and are not used.
4. Under TARGETS click **HifzWidgetExtension** → **General** → **Minimum Deployments**: set **iOS** to **16.0**
   (or lower than the iOS version on your iPhone).
5. Still on **HifzWidgetExtension**, open **Signing & Capabilities** and choose the same **Team** as in step 3.

**Optional, for the Quran font in the widget:** drag `android/app/src/main/res/font/amiri_quran.ttf` from Finder
into the **HifzWidget** folder in Xcode's sidebar, tick **HifzWidgetExtension** under "Add to targets", then in the
HifzWidget **Info** settings add the row **Fonts provided by application** with the item `amiri_quran.ttf`.
Without it the widget uses the iPhone's own Arabic font.

## 5. Let the app share the ayah with the widget (paid account only)

Do this for **both** targets, **App** and **HifzWidgetExtension**:
1. **Signing & Capabilities → + Capability → App Groups**.
2. Click **+** and add `group.com.hifzpath.app` (use exactly this name; it is written into the code).

## 6. Run it on your iPhone

1. Connect the iPhone to the Mac with a cable and unlock it. Tap **Trust** if asked.
2. On the iPhone: **Settings → Privacy & Security → Developer Mode → On** (the iPhone restarts).
3. In Xcode's top bar, make sure the scheme is **App**, and choose your iPhone as the destination.
4. Click **▶ Run**. The first build takes a few minutes.
5. With a free Apple ID, the iPhone may say "Untrusted Developer": go to **Settings → General → VPN & Device
   Management**, tap your Apple ID and **Trust**, then open the app.

## 7. Add the widget to the home screen

Open Hifz Path once (choose a language, continue). Then long-press an empty spot on the home screen → **+** (top
left) → search **Hifz Path** → choose a size → **Add Widget**.

**Lock screen:** long-press the lock screen → **Customize** → **Lock Screen** → tap the box under the clock (or the
line above it) → choose **Hifz Path**. The box under the clock shows a label like "Review today", the ayah's
opening words and its surah and ayah; the line above the clock shows "Review today · Al-Fatihah 3".

Tapping a widget opens the review if the ayah is due, otherwise the lesson with that ayah.

## When the app changes

After pulling new changes (`git pull`), run `npx cap sync ios` again, then **▶ Run** in Xcode.

## If something goes wrong

Copy the red error message from Xcode (the **Issue navigator**, the triangle icon in the left sidebar) and send it
to Claude. This iPhone code was written without a Mac to compile it, so a small fix on first build is possible.
