"""
Turns the Quran Muaalem model's output into word-by-word tajweed feedback.

How it works:
1. Build the expected pronunciation (a "phonetic script") of the ayah with
   quran_transcript. Some rules allow more than one correct length (for example
   madd 'arid can be 2, 4 or 6 counts), so we build every valid variant.
2. The model listens to the recording and writes down what it heard in the same
   phonetic script, plus the qualities (sifat) of each sound.
3. We pick the valid variant closest to what was heard, line the two up sound by
   sound, and describe every difference in plain language on the word it belongs to.

AI notice (required by the model's licence, and true): this is an AI model that
can make mistakes. It is an aid, not a replacement for a qualified teacher.
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass, field
from difflib import SequenceMatcher

import quran_transcript.alphabet as alph
from quran_transcript import Aya, MoshafAttributes, quran_phonetizer

P = alph.phonetics
MADD = {P.alif, P.yaa_madd, P.waw_madd}
VOWELS = {P.fatha, P.dama, P.kasra, P.fatha_momala, P.dama_mokhtalasa}
NASAL = {P.noon, P.meem, P.noon_mokhfah, P.meem_mokhfah}

LETTER_NAMES = {
    P.hamza: "ء", P.baa: "ب", P.taa: "ت", P.thaa: "ث", P.jeem: "ج", P.haa_mohmala: "ح",
    P.khaa: "خ", P.daal: "د", P.thaal: "ذ", P.raa: "ر", P.zay: "ز", P.seen: "س",
    P.sheen: "ش", P.saad: "ص", P.daad: "ض", P.taa_mofakhama: "ط", P.zaa_mofakhama: "ظ",
    P.ayn: "ع", P.ghyn: "غ", P.faa: "ف", P.qaf: "ق", P.kaf: "ك", P.lam: "ل",
    P.meem: "م", P.noon: "ن", P.haa: "ه", P.waw: "و", P.yaa: "ي",
    P.noon_mokhfah: "ن (ikhfa)", P.meem_mokhfah: "م (ikhfa)", P.hamza_mosahala: "ء (tas-heel)",
    P.alif: "ا", P.yaa_madd: "ي", P.waw_madd: "و", P.alif_momala: "ا (imala)",
}
VOWEL_NAMES = {P.fatha: "fatha", P.dama: "damma", P.kasra: "kasra",
               P.fatha_momala: "fatha with imala", P.dama_mokhtalasa: "shortened damma"}

# Valid choices in Hafs that the learner may follow. We accept any of them.
VARIANTS = {
    "madd_monfasel_len": [2, 4, 5],
    "madd_mottasel_len": [4, 5],
    "madd_mottasel_waqf": [4, 5, 6],
    "madd_aared_len": [2, 4, 6],
}
DEFAULT_MOSHAF = dict(madd_monfasel_len=4, madd_mottasel_len=4, madd_mottasel_waqf=4, madd_aared_len=4)
SIFA_CONFIDENCE = 0.95  # only report a sifa difference when the model is this sure
PHONEME_CONFIDENCE = 0.9  # only report a sound difference when the model is this sure of what it heard
SUBTLE_CONFIDENCE = 0.97  # vowels, shaddah and qalqalah are subtler, so we need more certainty


@dataclass
class Unit:
    """One sound: a letter (or a madd) with how many times it is held, its vowel and qalqalah."""
    base: str
    count: int = 1
    vowel: str = ""
    qalqala: bool = False
    start: int = 0          # position in the phoneme string, to find the word
    end: int = 0
    conf: float = 1.0       # the model's confidence in this sound (heard units only)

    @property
    def key(self) -> str:
        return ("MADD" if self.base in MADD else "") + self.base


def to_units(ph: str, probs: list[float] | None = None) -> list[Unit]:
    units: list[Unit] = []
    for i, ch in enumerate(ph):
        if units:
            units[-1].end = i
        if ch in VOWELS and units:
            units[-1].vowel = ch
        elif ch == P.qlqla and units:
            units[-1].qalqala = True
        elif ch == " " or ch == P.sakt:
            continue
        elif units and units[-1].base == ch and not units[-1].vowel and not units[-1].qalqala:
            units[-1].count += 1     # a held sound: shaddah, ghunnah or madd counts
        else:
            units.append(Unit(base=ch, start=i))
    if units:
        units[-1].end = len(ph)
    if probs:
        for u in units:
            span = probs[u.start:max(u.end, u.start + 1)]
            u.conf = min(span) if span else 1.0
    return units


@dataclass
class Reference:
    uthmani: str
    words: list[str]
    phonemes: str
    sifat: list
    ph_to_word: list[int]


def build_references(surah: int, ayah: int) -> list[Reference]:
    uthmani = Aya(surah, ayah).get().uthmani
    words = uthmani.split()
    word_of_char, w = [], 0
    for ch in uthmani:
        word_of_char.append(w)
        if ch == " ":
            w += 1
    refs, seen = [], set()
    for combo in itertools.product(*VARIANTS.values()):
        moshaf = MoshafAttributes(rewaya="hafs", **dict(zip(VARIANTS.keys(), combo)))
        try:
            out = quran_phonetizer(uthmani, moshaf, remove_spaces=True)
        except Exception:
            continue
        if out.phonemes in seen:
            continue
        seen.add(out.phonemes)
        size = max([len(out.phonemes)] + [mp.end for mp in out.mappings.uth_to_ph]) + 1
        ph_to_word = [0] * size
        for ci, mp in enumerate(out.mappings.uth_to_ph[: len(word_of_char)]):
            for k in range(mp.start, mp.end):
                ph_to_word[k] = word_of_char[ci]
        for k in range(1, len(ph_to_word)):           # fill gaps from the left
            if ph_to_word[k] < ph_to_word[k - 1]:
                ph_to_word[k] = ph_to_word[k - 1]
        refs.append(Reference(uthmani, words, out.phonemes, out.sifat, ph_to_word))
    return refs


def default_phonetizer_output(surah: int, ayah: int):
    uthmani = Aya(surah, ayah).get().uthmani
    return quran_phonetizer(uthmani, MoshafAttributes(rewaya="hafs", **DEFAULT_MOSHAF), remove_spaces=True)


@dataclass
class Issue:
    word: int
    kind: str
    message: str

    def as_dict(self):
        return {"word": self.word, "kind": self.kind, "message": self.message}


def counts(n: int, lang: str = "en") -> str:
    return msg(lang, "count" if n == 1 else "counts", n=n)

# Messages shown to the learner, in English and Spanish. Placeholders are filled with str.format.
MESSAGES = {
    "en": {
        "count": "{n} count", "counts": "{n} counts",
        "madd_short": "Madd too short: held about {got}, it needs {want}.",
        "madd_long": "Madd too long: held about {got}, it needs {want}.",
        "ghunnah_short": "Ghunnah on {l} too short: hold the nasal sound for about 2 counts.",
        "shaddah_missing": "Shaddah on {l} not held: the letter should be doubled.",
        "shaddah_extra": "{l} doubled where it should be single.",
        "vowel_wrong": "Wrong vowel on {l}: heard {got}, it should be {want}.",
        "vowel_missing": "Vowel missing on {l}: it should have a {want}.",
        "vowel_extra": "Extra vowel on {l}: it should have sukun.",
        "qalqalah_missing": "Qalqalah missing on {l}: give it a light echo.",
        "qalqalah_extra": "No qalqalah on {l} here.",
        "letter": "Heard {got} instead of {want}. Check where the letter is pronounced (makhraj).",
        "missing": "Missing sound: {want}.",
        "extra": "Extra sound: {got}.",
        "sifa": "The letter {l} sounded {got}, it should be {want}.",
        "notice": "This feedback comes from an AI model and can be wrong. It is an aid, not a replacement for a qualified Quran teacher.",
    },
    "es": {
        "count": "{n} tiempo", "counts": "{n} tiempos",
        "madd_short": "Madd demasiado corto: duró {got}, necesita {want}.",
        "madd_long": "Madd demasiado largo: duró {got}, necesita {want}.",
        "ghunnah_short": "Gunna en {l} demasiado corta: mantén el sonido nasal unos 2 tiempos.",
        "shaddah_missing": "Shadda en {l} no sostenida: la letra debe sonar doble.",
        "shaddah_extra": "{l} sonó doble cuando debería ser simple.",
        "vowel_wrong": "Vocal incorrecta en {l}: se oyó {got}, debería ser {want}.",
        "vowel_missing": "Falta la vocal en {l}: debería llevar {want}.",
        "vowel_extra": "Vocal de más en {l}: debería llevar sukún.",
        "qalqalah_missing": "Falta la qalqala en {l}: dale un ligero rebote.",
        "qalqalah_extra": "Aquí {l} no lleva qalqala.",
        "letter": "Se oyó {got} en lugar de {want}. Revisa dónde se pronuncia la letra (makhraj).",
        "missing": "Falta un sonido: {want}.",
        "extra": "Sonido de más: {got}.",
        "sifa": "La letra {l} sonó {got}, debería ser {want}.",
        "notice": "Estas correcciones vienen de un modelo de IA y pueden equivocarse. Son una ayuda, no sustituyen a un maestro de Corán cualificado.",
    },
}
VOWEL_NAMES_ES = {"fatha": "fatha", "damma": "damma", "kasra": "kasra", "fatha with imala": "fatha con imala", "shortened damma": "damma abreviada"}
SIFA_LABELS_ES = {"heavy (tafkheem)": "pesada (tafjim)", "light (tarqeeq)": "ligera (tarqiq)", "slightly heavy": "algo pesada",
                  "with ghunnah": "con gunna", "without ghunnah": "sin gunna", "with qalqalah": "con qalqala", "without qalqalah": "sin qalqala"}


def msg(lang: str, key: str, **kw) -> str:
    table = MESSAGES.get(lang, MESSAGES["en"])
    return table.get(key, MESSAGES["en"][key]).format(**kw)


def vname(lang: str, v: str) -> str:
    n = VOWEL_NAMES.get(v, v)
    return VOWEL_NAMES_ES.get(n, n) if lang == "es" else n


def slabel(lang: str, label: str) -> str:
    return SIFA_LABELS_ES.get(label, label) if lang == "es" else label


def name(ch: str) -> str:
    return LETTER_NAMES.get(ch, ch)


def compare(ref: Reference, heard: str, probs: list[float] | None = None, lang: str = "en") -> list[Issue]:
    exp_u, got_u = to_units(ref.phonemes), to_units(heard, probs)
    sure = lambda us: all(u.conf >= PHONEME_CONFIDENCE for u in us)
    sm = SequenceMatcher(None, [u.key for u in exp_u], [u.key for u in got_u], autojunk=False)
    issues: list[Issue] = []
    word_of = lambda u: ref.ph_to_word[min(u.start, len(ref.ph_to_word) - 1)]
    last_word = lambda: issues[-1].word if issues else 0

    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            for e, g in zip(exp_u[i1:i2], got_u[j1:j2]):
                if g.conf < PHONEME_CONFIDENCE:
                    continue
                subtle_ok = g.conf >= SUBTLE_CONFIDENCE
                w = word_of(e)
                if e.base in MADD and g.count != e.count:
                    if g.count < e.count:
                        issues.append(Issue(w, "madd", msg(lang, "madd_short", got=counts(g.count, lang), want=counts(e.count, lang))))
                    else:
                        issues.append(Issue(w, "madd", msg(lang, "madd_long", got=counts(g.count, lang), want=counts(e.count, lang))))
                elif e.base in NASAL and g.count < e.count and e.count >= 2:
                    issues.append(Issue(w, "ghunnah", msg(lang, "ghunnah_short", l=name(e.base))))
                elif e.count >= 2 and g.count < e.count and subtle_ok:
                    issues.append(Issue(w, "shaddah", msg(lang, "shaddah_missing", l=name(e.base))))
                elif e.count < g.count and e.base not in MADD and subtle_ok:
                    issues.append(Issue(w, "shaddah", msg(lang, "shaddah_extra", l=name(e.base))))
                if e.vowel != g.vowel and subtle_ok:
                    if e.vowel and g.vowel:
                        issues.append(Issue(w, "vowel", msg(lang, "vowel_wrong", l=name(e.base), got=vname(lang, g.vowel), want=vname(lang, e.vowel))))
                    elif e.vowel:
                        issues.append(Issue(w, "vowel", msg(lang, "vowel_missing", l=name(e.base), want=vname(lang, e.vowel))))
                    else:
                        issues.append(Issue(w, "vowel", msg(lang, "vowel_extra", l=name(e.base))))
                if not subtle_ok:
                    continue
                if e.qalqala and not g.qalqala:
                    issues.append(Issue(w, "qalqalah", msg(lang, "qalqalah_missing", l=name(e.base))))
                elif g.qalqala and not e.qalqala:
                    issues.append(Issue(w, "qalqalah", msg(lang, "qalqalah_extra", l=name(e.base))))
        elif op == "replace":
            if not sure(got_u[j1:j2]):
                continue
            exp_txt = "".join(name(u.base) for u in exp_u[i1:i2])
            got_txt = "".join(name(u.base) for u in got_u[j1:j2])
            issues.append(Issue(word_of(exp_u[i1]), "letter",
                                msg(lang, "letter", got=got_txt, want=exp_txt)))
        elif op == "delete":
            # a missing sound right next to sounds the model was unsure about is too uncertain to report
            near = got_u[max(0, j1 - 1): j1 + 1]
            if i2 - i1 < 2 and near and not sure(near):
                continue      # a single missing sound next to uncertain ones; two or more missing are always reported
            exp_txt = "".join(name(u.base) for u in exp_u[i1:i2])
            issues.append(Issue(word_of(exp_u[i1]), "missing", msg(lang, "missing", want=exp_txt)))
        elif op == "insert":
            if not sure(got_u[j1:j2]):
                continue
            got_txt = "".join(name(u.base) for u in got_u[j1:j2])
            w = word_of(exp_u[i1]) if i1 < len(exp_u) else last_word()
            issues.append(Issue(w, "extra", msg(lang, "extra", got=got_txt)))
    return issues


SIFA_MESSAGES = {
    "tafkheem_or_taqeeq": {"mofakham": "heavy (tafkheem)", "moraqaq": "light (tarqeeq)", "low_mofakham": "slightly heavy"},
    "ghonna": {"maghnoon": "with ghunnah", "not_maghnoon": "without ghunnah"},
    "qalqla": {"moqalqal": "with qalqalah", "not_moqalqal": "without qalqalah"},
}


def compare_sifat(ref: Reference, model_sifat: list, lang: str = "en") -> list[Issue]:
    """Compare letter qualities for sound groups the model heard exactly as expected."""
    exp_groups = [s.phonemes for s in ref.sifat]
    got_groups = [s.phonemes_group for s in model_sifat]
    starts, pos = [], 0
    for g in exp_groups:
        starts.append(pos)
        pos += len(g)
    sm = SequenceMatcher(None, exp_groups, got_groups, autojunk=False)
    issues = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op != "equal":
            continue
        for ei, gi in zip(range(i1, i2), range(j1, j2)):
            e, g = ref.sifat[ei], model_sifat[gi]
            for attr, labels in SIFA_MESSAGES.items():
                want, got = getattr(e, attr, None), getattr(g, attr, None)
                if not want or got is None or got.text == want or got.prob < SIFA_CONFIDENCE:
                    continue
                if attr == "qalqla":
                    continue      # already covered by the phoneme comparison
                letter = name(exp_groups[ei][0])
                w = ref.ph_to_word[min(starts[ei], len(ref.ph_to_word) - 1)]
                issues.append(Issue(w, attr if attr != "tafkheem_or_taqeeq" else "tafkheem",
                                    msg(lang, "sifa", l=letter, got=slabel(lang, labels.get(got.text, got.text)), want=slabel(lang, labels.get(want, want)))))
    return issues


def analyse(surah: int, ayah: int, heard: str, model_sifat: list, probs: list[float] | None = None, lang: str = "en") -> dict:
    refs = build_references(surah, ayah)
    best = min(refs, key=lambda r: _distance(r.phonemes, heard))
    similarity = SequenceMatcher(None, best.phonemes, heard, autojunk=False).ratio()
    issues = compare(best, heard, probs, lang) + compare_sifat(best, model_sifat, lang)
    # one entry per (word, message), in reading order
    seen, uniq = set(), []
    for it in sorted(issues, key=lambda x: x.word):
        k = (it.word, it.message)
        if k not in seen:
            seen.add(k)
            uniq.append(it)
    bad_words = {it.word for it in uniq}
    return {
        "surah": surah,
        "ayah": ayah,
        "same_ayah": similarity >= 0.72,
        "similarity": round(similarity, 3),
        "words": [{"text": w, "ok": i not in bad_words} for i, w in enumerate(best.words)],
        "issues": [it.as_dict() for it in uniq],
        "expected_phonemes": best.phonemes,
        "heard_phonemes": heard,
        "notice": msg(lang, "notice"),
    }


def _distance(a: str, b: str) -> float:
    return 1 - SequenceMatcher(None, a, b, autojunk=False).ratio()
