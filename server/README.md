---
title: Hifz Path Tajweed
emoji: 📖
colorFrom: blue
colorTo: yellow
sdk: docker
app_port: 7860
pinned: false
license: other
---

# Hifz Path tajweed checker

A small web service that listens to a recitation of one ayah and returns word-by-word tajweed feedback.
It runs the [Quran Muaalem](https://github.com/obadx/quran-muaalem) model, then compares what it heard with the
expected pronunciation of the ayah (Hafs ʿan ʿĀṣim), allowing every valid madd length.

> **AI notice:** this feedback comes from an AI model and can be wrong. It is an aid, not a replacement for a
> qualified Quran teacher, because the Quran is received through oral transmission (mushāfahah).

## API

`POST /check` with form fields `audio` (any recording format), `surah` (1–114) and `ayah`.

```json
{
  "same_ayah": true,
  "words": [{"text": "قُلْ", "ok": true}, ...],
  "issues": [{"word": 2, "kind": "madd", "message": "Madd too short: held about 1 count, it needs 2 counts."}],
  "notice": "This feedback comes from an AI model and can be wrong..."
}
```

`kind` is one of `missing`, `extra`, `letter`, `vowel`, `madd`, `ghunnah`, `shaddah`, `qalqalah`, `tafkheem`, `ghonna`.

## Run locally

```bash
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
uvicorn app:app --port 7860
```

## Licence

The Quran Muaalem model is under the QML 1.0 licence (Apache 2.0 with added conditions): apps that use it must show
the AI notice above, must not show advertisements, and must keep a free way to use it.
