"""
Hifz Path tajweed server.

POST /check   form fields: audio (file), surah (int), ayah (int)
GET  /        health check

Run locally:   uvicorn app:app --port 7860
"""

import os
import subprocess
import tempfile
import threading

import numpy as np
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from tajweed import analyse, default_phonetizer_output

SAMPLE_RATE = 16000
MAX_SECONDS = 90
MAX_BYTES = 15 * 1024 * 1024
AYAH_COUNTS = [7, 286, 200, 176, 120, 165, 206, 75, 129, 109, 123, 111, 43, 52, 99, 128, 111, 110, 98, 135, 112, 78, 118, 64, 77, 227, 93, 88, 69, 60, 34, 30, 73, 54, 45, 83, 182, 88, 75, 85, 54, 53, 89, 59, 37, 35, 38, 29, 18, 45, 60, 49, 62, 55, 78, 96, 29, 22, 24, 13, 14, 11, 11, 18, 12, 12, 30, 52, 52, 44, 28, 28, 20, 56, 40, 31, 50, 40, 46, 42, 29, 19, 36, 25, 22, 17, 19, 26, 30, 20, 15, 21, 11, 8, 8, 19, 5, 8, 8, 11, 11, 8, 3, 9, 5, 4, 7, 3, 6, 3, 5, 4, 5, 6]

app = FastAPI(title="Hifz Path tajweed checker")
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ.get("ALLOWED_ORIGINS", "*").split(","),
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

_model = None
_lock = threading.Lock()


def model():
    global _model
    if _model is None:
        from quran_muaalem import Muaalem
        import torch
        _model = Muaalem(device="cuda" if torch.cuda.is_available() else "cpu")
    return _model


@app.on_event("startup")
def warm_up():
    threading.Thread(target=model, daemon=True).start()


ERRORS = {
    "unreadable": {"en": "Could not read the recording. Try recording again.", "es": "No se pudo leer la grabación. Intenta grabar de nuevo.", "fr": "Impossible de lire l'enregistrement. Réessayez d'enregistrer.", "ar": "تعذّرت قراءة التسجيل. حاول التسجيل مرة أخرى."},
    "no_ayah": {"en": "That surah and ayah do not exist.", "es": "Esa sura y aleya no existen.", "fr": "Cette sourate ou ce verset n'existe pas.", "ar": "هذه السورة أو الآية غير موجودة."},
    "too_long": {"en": "The recording is too long.", "es": "La grabación es demasiado larga.", "fr": "L'enregistrement est trop long.", "ar": "التسجيل طويل جدًا."},
    "too_short": {"en": "The recording is too short. Recite the whole ayah.", "es": "La grabación es muy corta. Recita la aleya completa.", "fr": "L'enregistrement est trop court. Récitez tout le verset.", "ar": "التسجيل قصير جدًا. اقرأ الآية كاملة."},
    "silent": {"en": "The recording is silent. Check your microphone.", "es": "La grabación no tiene sonido. Revisa tu micrófono.", "fr": "L'enregistrement est silencieux. Vérifiez votre micro.", "ar": "التسجيل صامت. تحقّق من الميكروفون."},
}


def fail(status: int, key: str, lang: str):
    raise HTTPException(status, ERRORS[key].get(lang, ERRORS[key]["en"]))


def decode(data: bytes, lang: str = "en") -> np.ndarray:
    """Any audio format the browser records (webm/opus, mp4/aac, wav...) -> 16 kHz mono floats."""
    # Save to a file first: iPhone recordings (MP4/M4A) keep their index at the end of the file,
    # which ffmpeg cannot reach when the audio is streamed in through a pipe.
    with tempfile.NamedTemporaryFile(suffix=".audio") as f:
        f.write(data)
        f.flush()
        proc = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", f.name, "-t", str(MAX_SECONDS), "-f", "f32le", "-ac", "1", "-ar", str(SAMPLE_RATE), "pipe:1"],
            capture_output=True, timeout=60,
        )
    if proc.returncode != 0 or not proc.stdout:
        fail(400, "unreadable", lang)
    return np.frombuffer(proc.stdout, dtype=np.float32)


@app.get("/")
def health():
    return {"status": "ok", "model_loaded": _model is not None}


@app.post("/check")
async def check(audio: UploadFile = File(...), surah: int = Form(...), ayah: int = Form(...), lang: str = Form("en")):
    lang = lang if lang in ("en", "es", "fr", "ar") else "en"
    if not (1 <= surah <= 114) or not (1 <= ayah <= AYAH_COUNTS[surah - 1]):
        fail(400, "no_ayah", lang)
    data = await audio.read()
    if len(data) > MAX_BYTES:
        fail(413, "too_long", lang)
    wave = decode(data, lang)
    if len(wave) < SAMPLE_RATE * 0.5:
        fail(400, "too_short", lang)
    if np.max(np.abs(wave)) < 0.01:
        fail(400, "silent", lang)
    # a little silence on both sides helps the model hear the first and last sounds
    pad = np.zeros(int(0.4 * SAMPLE_RATE), dtype=np.float32)
    wave = np.concatenate([pad, wave, pad])

    ref = default_phonetizer_output(surah, ayah)
    with _lock:   # one recording at a time keeps memory use predictable on a small server
        out = model()([wave], [ref], sampling_rate=SAMPLE_RATE)[0]
    probs = [float(p) for p in out.phonemes.probs]
    return analyse(surah, ayah, out.phonemes.text, out.sifat, probs, lang)
