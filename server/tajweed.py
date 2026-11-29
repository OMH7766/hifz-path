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


def counts(n: int) -> str:
    return f"{n} count" + ("" if n == 1 else "s")


def name(ch: str) -> str:
    return LETTER_NAMES.get(ch, ch)


def compare(ref: Reference, heard: str, probs: list[float] | None = None) -> list[Issue]:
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
                        issues.append(Issue(w, "madd", f"Madd too short: held about {counts(g.count)}, it needs {counts(e.count)}."))
                    else:
                        issues.append(Issue(w, "madd", f"Madd too long: held about {counts(g.count)}, it needs {counts(e.count)}."))
                elif e.base in NASAL and g.count < e.count and e.count >= 2:
                    issues.append(Issue(w, "ghunnah", f"Ghunnah on {name(e.base)} too short: hold the nasal sound for about 2 counts."))
                elif e.count >= 2 and g.count < e.count and subtle_ok:
                    issues.append(Issue(w, "shaddah", f"Shaddah on {name(e.base)} not held: the letter should be doubled."))
                elif e.count < g.count and e.base not in MADD and subtle_ok:
                    issues.append(Issue(w, "shaddah", f"{name(e.base)} doubled where it should be single."))
                if e.vowel != g.vowel and subtle_ok:
                    if e.vowel and g.vowel:
                        issues.append(Issue(w, "vowel", f"Wrong vowel on {name(e.base)}: heard {VOWEL_NAMES.get(g.vowel, g.vowel)}, it should be {VOWEL_NAMES.get(e.vowel, e.vowel)}."))
                    elif e.vowel:
                        issues.append(Issue(w, "vowel", f"Vowel missing on {name(e.base)}: it should have a {VOWEL_NAMES.get(e.vowel, e.vowel)}."))
                    else:
                        issues.append(Issue(w, "vowel", f"Extra vowel on {name(e.base)}: it should have sukun."))
                if not subtle_ok:
                    continue
                if e.qalqala and not g.qalqala:
                    issues.append(Issue(w, "qalqalah", f"Qalqalah missing on {name(e.base)}: give it a light echo."))
                elif g.qalqala and not e.qalqala:
                    issues.append(Issue(w, "qalqalah", f"No qalqalah on {name(e.base)} here."))
        elif op == "replace":
            if not sure(got_u[j1:j2]):
                continue
            exp_txt = "".join(name(u.base) for u in exp_u[i1:i2])
            got_txt = "".join(name(u.base) for u in got_u[j1:j2])
            issues.append(Issue(word_of(exp_u[i1]), "letter",
                                f"Heard {got_txt} instead of {exp_txt}. Check where the letter is pronounced (makhraj)."))
        elif op == "delete":
            # a missing sound right next to sounds the model was unsure about is too uncertain to report
            near = got_u[max(0, j1 - 1): j1 + 1]
            if i2 - i1 < 2 and near and not sure(near):
                continue      # a single missing sound next to uncertain ones; two or more missing are always reported
            exp_txt = "".join(name(u.base) for u in exp_u[i1:i2])
            issues.append(Issue(word_of(exp_u[i1]), "missing", f"Missing sound: {exp_txt}."))
        elif op == "insert":
            if not sure(got_u[j1:j2]):
                continue
            got_txt = "".join(name(u.base) for u in got_u[j1:j2])
            w = word_of(exp_u[i1]) if i1 < len(exp_u) else last_word()
            issues.append(Issue(w, "extra", f"Extra sound: {got_txt}."))
    return issues


SIFA_MESSAGES = {
    "tafkheem_or_taqeeq": {"mofakham": "heavy (tafkheem)", "moraqaq": "light (tarqeeq)", "low_mofakham": "slightly heavy"},
    "ghonna": {"maghnoon": "with ghunnah", "not_maghnoon": "without ghunnah"},
    "qalqla": {"moqalqal": "with qalqalah", "not_moqalqal": "without qalqalah"},
}


def compare_sifat(ref: Reference, model_sifat: list) -> list[Issue]:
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
                                    f"The letter {letter} sounded {labels.get(got.text, got.text)}, it should be {labels.get(want, want)}."))
    return issues


def analyse(surah: int, ayah: int, heard: str, model_sifat: list, probs: list[float] | None = None) -> dict:
    refs = build_references(surah, ayah)
    best = min(refs, key=lambda r: _distance(r.phonemes, heard))
    similarity = SequenceMatcher(None, best.phonemes, heard, autojunk=False).ratio()
    issues = compare(best, heard, probs) + compare_sifat(best, model_sifat)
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
        "notice": "This feedback comes from an AI model and can be wrong. It is an aid, not a replacement for a qualified Quran teacher.",
    }


def _distance(a: str, b: str) -> float:
    return 1 - SequenceMatcher(None, a, b, autojunk=False).ratio()
