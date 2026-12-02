# Hifz Path

A free app for memorizing the Quran in short daily lessons, with recitation audio and AI tajweed feedback.
No ads, no account: progress stays on your device.

**Use it:** https://omh7766.github.io/hifz-path/ (on a phone, use "Add to Home Screen" to install it like an app).

## What it does

- **A path of short lessons:** Al-Fatihah, then Juz ʿAmma from An-Nas back to An-Naba. Any of the 114 surahs can be added.
- **Each lesson:** hear a new ayah (Mishary Rashid Alafasy) and repeat it, then fill in missing words, build the ayah
  word by word, choose the next ayah, match its meaning, and finally recite it from memory.
- **Tajweed check:** record your recitation and an AI model points out missing or changed sounds, madd lengths,
  ghunnah, qalqalah and heavy/light letters, on the exact word.
- **Spaced review:** each ayah comes back after 1, 2, 4, 8, 16, 32… days, sooner if you miss it.
- **Streaks, XP and a daily goal**, and it works offline once a surah has been opened.
- **English, Español, Français or العربية:** the interface, the meaning of each ayah and the tajweed notes. It starts in the phone's language; change it with the language button at the top. Arabic mode is right-to-left and shows At-Tafsir Al-Muyassar under each ayah.
- **Sound you control:** recitation plays even when an iPhone is on silent; tap the speaker icon at the top to mute.

> Tajweed feedback comes from an AI model and can be wrong. It is an aid, not a replacement for a qualified
> Quran teacher.

## How it is built

| Folder | What it is |
|---|---|
| `docs/` | The web app, served by GitHub Pages. Plain HTML, CSS and JavaScript, no build step needed to run it. |
| `docs/s/` | Quran text, one JSON file per surah: `[arabic, transliteration, english]` for each ayah. |
| `docs/m/es`, `docs/m/fr`, `docs/m/ar` | Meanings per language, one file per surah: `[text, footnote]` for each ayah. |
| `docs/audio/` | Recitation audio, one MP3 per surah; ayah start times are inside `index.html`. |
| `docs/config.js` | The address of the tajweed server. |
| `firebase/firestore.rules` | Security rules for the progress database (paste into the Firebase console). |
| `server/` | The tajweed server: FastAPI + the Quran Muaalem model, deployed as a Hugging Face Space. |

### How the tajweed check works

1. The app records the learner with the browser's `MediaRecorder` and sends the audio, surah and ayah to the server.
2. The server converts the audio to 16 kHz, and the Quran Muaalem model writes down the sounds it heard in a
   Quranic phonetic script, plus the qualities (sifat) of each sound.
3. The server builds the expected pronunciation of the ayah for every valid choice in Hafs (for example madd ʿarid
   of 2, 4 or 6 counts), picks the one closest to what was heard, and lines them up sound by sound.
4. Each difference becomes a plain-language note on its word. Differences the model is unsure about are not reported.

Tested on all 571 ayahs of Al-Fatihah and Juz ʿAmma recited correctly by Alafasy: see the numbers in the
latest commit messages. It has not yet been tested on real learners' mistakes.

## Run it yourself

```bash
cd docs && npx serve -l 8000      # then open http://localhost:8000
```

Use a server that supports HTTP range requests (like `serve` above or GitHub Pages): the app jumps to each ayah
inside a surah's audio file, which Python's `http.server` does not support.

To run the tajweed server locally, see `server/README.md`, then put `http://localhost:7860` in `docs/config.js`.

## Android app and home-screen widget

`android/` and `ios/` are Capacitor projects that wrap the web app in `docs/` and add an **"Ayah for you"
widget** (home screen on Android; home screen and lock screen on iPhone): one ayah (due for review, else the newest learned, else the next on the path), why it was chosen, and its
meaning. The web app sends it to the widget through the `HifzWidget` plugin
(`android/app/src/main/java/com/hifzpath/app/`); tapping the widget opens the app on that ayah.

```bash
npm install
npx cap sync android                      # copy docs/ into the app
cd android && ./gradlew assembleDebug     # app/build/outputs/apk/debug/app-debug.apk
./gradlew testDebugUnitTest               # widget tests (Robolectric)
```

For the iPhone app and widget, see **[ios/IPHONE.md](ios/IPHONE.md)** (built on a Mac with Xcode).

Needs JDK 17+ and the Android SDK (platform 34, build-tools 34). In the app, sign-in is by email only for now:
Google blocks its sign-in pop-up inside apps. The Amiri Quran font in the widget is under the SIL Open Font
License (`android/licenses/`).

## Accounts, privacy and usage counts

Signing in is optional. Without an account, progress stays on the learner's device. With an account (Google or
email and password, through Firebase Authentication), progress is also saved in Firestore at `users/<user id>` and
merged between devices, so nothing learned on either device is lost. Only the signed-in person can read or write
their document: see `firebase/firestore.rules`. Accounts can be deleted from Progress → Settings. Visits are counted with [GoatCounter](https://www.goatcounter.com)
(no cookies, no personal data); the dashboard is at https://hifzpath.goatcounter.com. Besides page views, the app
sends a few anonymous events: `lesson-complete`, `review-complete`, `tajweed-check`, `opened-installed-app`
and `language-en` / `language-es`. Recordings are sent to the tajweed server only to be checked.

## Sources and licences

- **Quran text:** Uthmani script from The Noble Qurʾan Encyclopedia (quranenc.com), English translation by Saheeh
  International, Spanish translation by Muhammad Isa García (QuranEnc edition 1.0.2) and French translation by Rachid Maach (QuranEnc edition 1.0.3), both with the translators' footnotes, and At-Tafsir Al-Muyassar (King Fahd Complex) for Arabic, all from the [QuranEnc API](https://quranenc.com/en/home), transliteration from Tanzil.net, through the [`quran-json`](https://github.com/risan/quran-json)
  package (CC BY-SA 4.0, see `docs/s/LICENSE-quran-json.txt`).
- **Recitation:** Mishary Rashid Alafasy, from versebyversequran.com via
  [QuranHub](https://github.com/QuranHub/quran-audio-hafs-alafasy). Check versebyversequran.com's licence terms
  before redistributing the audio.
- **Tajweed model:** [Quran Muaalem](https://github.com/obadx/quran-muaalem) by obadx, QML 1.0 licence: the AI
  notice must be shown, no advertisements, and a free way to use it must remain.
