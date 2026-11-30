# Tests

`node tests/smoke.js` (from the repository root) checks:

- the Quran data: 114 surahs, 6236 ayah, each with Arabic, transliteration, English and Spanish, and audio timings that match;
- the app in English and Spanish on a phone-sized screen: every tab, a whole lesson, automatic recitation,
  the mute and language buttons, saving progress, jumping to the right ayah in the audio, and no JavaScript errors;
- the live tajweed server: a correct recitation comes back clean, and the wrong ayah is caught.

It needs Node.js, Playwright with Chromium, and ffmpeg. `SKIP_SERVER=1` skips the server check.
`node tests/serve.js docs 8000` serves the app locally with HTTP range support, which the audio needs.
