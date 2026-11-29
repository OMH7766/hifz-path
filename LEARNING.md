# Building Hifz Path: a learning guide

This is your course for building a free Quran memorization app yourself, one step at a time.
Every lesson adds one feature and teaches the computer science behind it.
Don't copy ahead. Type the changes yourself, break things, and fix them. That is where the learning happens.

`reference/prototype.html` is the finished prototype we built earlier, kept as a map of where we're heading.
Peek at it when you're stuck, but don't build by copying it. It is one large file written for the claude.ai page format,
and part of it (the `claude.use(...)` calls) only works there. We are rebuilding it properly, in pieces you understand.

---

## The big idea: how the whole app works

Every screen in the app, from showing an ayah to a full lesson, runs on the same loop:

```
STATE ──render()──▶ SCREEN ──user clicks──▶ EVENT ──changes──▶ STATE ──▶ ...
```

- **Data**: the Quran text, stored as JSON files in `data/`. It never changes.
- **State**: variables describing where the user is: which ayah, their score, their streak.
- **Render**: a function that redraws the screen from the state.
- **Events**: code that runs on clicks and key presses. It changes the state, then calls render.

If you understand that loop, you understand the app. Lesson 1 is that loop in about 60 lines.

## Why a website first (and how it stays free)

| Option | Cost | Notes |
|---|---|---|
| Website on **GitHub Pages** | Free | Anyone with the link can use it, on a phone or computer. |
| Make it a **PWA** (Progressive Web App) | Free | Users tap "Add to Home Screen" and it acts like an app, even offline. |
| Apple App Store | About $99 per year | Also needs a Mac to build. Check current prices. |
| Google Play | About $25, paid once | Check current prices. |

So the plan is: **website → PWA → (maybe later) app stores.** Everything you learn carries over.

## Tools to install

1. **VS Code**, the code editor (free).
2. **Google Chrome**, which has good developer tools. Press F12 to open them.
3. **Git** plus a **GitHub account**, to save versions of your code and publish it.
4. One way to run a local server. Pick either:
   - the VS Code extension **"Live Server"** (right-click `index.html`, then "Open with Live Server"), or
   - **Python**: run `python -m http.server 8000` in this folder, then open http://localhost:8000

**Why a server?** If you double-click `index.html`, the browser opens it as a file (`file://`).
For security, browsers block `fetch()` from loading other files that way, so the app shows "Could not load the surah."
A local server serves the files the same way a real website does.

---

## Roadmap

| # | Feature you build | What you learn |
|---|---|---|
| 1 | Show a surah, one ayah at a time | HTML, CSS, variables, functions, `fetch`, the DOM, events |
| 2 | Pick any surah from a list | Arrays, loops, `map`/`filter`, generating HTML from data |
| 3 | First exercise: "Which word is missing?" | Randomness, shuffling (Fisher–Yates), comparing answers |
| 4 | A full lesson made of several exercises | Queues, putting a wrong answer back in the queue, a simple state machine |
| 5 | Remember progress between visits | `localStorage`, JSON, saving and loading state |
| 6 | XP, streaks, daily goal | Working with dates, edge cases (midnight, time zones) |
| 7 | Spaced repetition: review at the right time | The Leitner-box algorithm, sorting by due date |
| 8 | "Build the ayah" word-order exercise | Array manipulation, comparing sequences |
| 9 | Recite aloud with word checking | The Web Speech API, Arabic text normalization, **edit distance** (dynamic programming) |
| 10 | Record yourself | `MediaRecorder`, Blobs, microphone permissions |
| 11 | Publish on GitHub Pages | Git, commits, pushing, hosting |
| 12 | Make it installable and offline | PWA: manifest file, service worker, caching |
| 13 | (Advanced) Tajweed feedback | Python, building an API, running a speech model on a server |

Lesson 9 is worth looking forward to. Checking a recitation is a classic algorithm from your CS courses:
the same dynamic-programming idea used by spell checkers and DNA comparison.

---

## Lesson 1: Show a surah, one ayah at a time

### Run it
1. Open this folder in VS Code.
2. Start a local server (see "Tools to install" above) and open the page.
3. You should see Surah Al-Ikhlas, ayah 1, with working Previous and Next buttons.

### Read the code in this order
1. **`index.html`**: the structure. Notice that every element the code changes has an `id`.
2. **`style.css`**: the look. Notice the colour variables in `:root`.
3. **`data/surahs/112.json`**: the data. It is an object with a `verses` array of 4 objects.
4. **`app.js`**: the behaviour. Its sections are numbered 1 to 6 and follow the loop above.

### Experiments (do each one, and predict what happens before you run it)
1. Change `SURAH_NUMBER` to `1`, then to `114`. What changed on screen, and why didn't you have to touch the HTML?
2. In `start()`, set `currentIndex = 2;` just before `render()`. Which ayah appears first?
3. Change `SURAH_NUMBER` to `999` and reload. Then open the Console (F12) and read the error. Which line of code produced the message on screen?
4. Delete the line `prevButton.disabled = ...` and click Previous on ayah 1. What breaks? Read the error in the Console.
   (Then put the line back.)

### Exercises (write the code yourself)
1. **Keyboard keys.** Make the Right and Left arrow keys work like the buttons.
   *Hint:* `document.addEventListener('keydown', (event) => { ... })`. Then look at `event.key`.
   Careful: Arabic reads right to left, so which arrow should mean "next"? Decide, and write a comment explaining your choice.
2. **Hide translation.** Add a button that shows and hides the English translation.
   *Hint:* add a state variable `let showTranslation = true;`. The click handler flips it, then `render()` uses it.
   Don't hide the element directly in the click handler. Keep the loop!
3. **Progress bar.** Show a bar that fills up as you move through the surah.
   *Hint:* a `<div>` inside a `<div>`, with the inner one's `style.width` set to a percentage in `render()`.
4. **Challenge: Hide words.** Add a "Test me" button that hides the last word of the ayah, then the last two words, and so on.
   *Hint:* `verse.arabic.split(' ')` gives you an array of words. `.slice()` and `.join(' ')` will help.
   This is the first real memorization feature!

### You're ready for Lesson 2 when you can explain…
- what happens, step by step, between clicking "Next ayah" and seeing the new ayah;
- why `render()` reads the state instead of the click handler changing the text directly;
- what `await` is waiting for in `loadSurah`;
- why opening the file without a server fails.

When you're done, show me your code. I'll review it like a teacher would, then we start Lesson 2.

---

## About the Quran data (important before publishing)

- The Arabic is the Uthmani text from The Noble Qur'an Encyclopedia (quranenc.com). The English is Saheeh International.
  The transliteration is from Tanzil.net. It all comes through the open-source `quran-json` package, version 3.1.2.
- That package is licensed **CC BY-SA 4.0** (see `data/LICENSE-quran-json.txt`). When you publish, you must:
  - credit the source in the app (an "About" or "Sources" line is enough), and
  - share the data under the same licence. This licence covers the data files, not your own code.
- Never edit the Quran text by hand. If something looks wrong, check it against a trusted mushaf and the original source.
