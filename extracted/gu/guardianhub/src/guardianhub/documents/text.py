"""Text utilities with no heavy dependencies: normalisation, script and language hints, hashing, near-duplicates,
token estimates. Good enough to run everywhere; a service can swap in a real language identifier later.
"""

from __future__ import annotations

import hashlib
import re
import unicodedata
from typing import Iterable, List

_ZERO_WIDTH = dict.fromkeys(map(ord, "​‎‏﻿­"), None)   # keep ZWJ/ZWNJ: Devanagari uses them
_WS = re.compile(r"[ \t\r\f\v ]+")
_BLANK_LINES = re.compile(r"\n{3,}")
_WORD = re.compile(r"[\wऀ-ॿ]+", re.UNICODE)


def normalize_text(text: str) -> str:
    """NFC, no zero-width noise, single spaces, at most one blank line."""
    t = unicodedata.normalize("NFC", text or "").translate(_ZERO_WIDTH)
    t = _WS.sub(" ", t)
    t = "\n".join(line.strip() for line in t.split("\n"))
    return _BLANK_LINES.sub("\n\n", t).strip()


def words(text: str) -> List[str]:
    return _WORD.findall(text or "")


def estimate_tokens(text: str) -> int:
    """A tokenizer-free estimate (subword models split Indic words more, hence the higher factor)."""
    ws = words(text)
    if not ws:
        return 0
    indic = sum(1 for w in ws if any("ऀ" <= ch <= "ॿ" for ch in w))
    return int(round((len(ws) - indic) * 1.3 + indic * 2.0))


_PIECE = re.compile(r"[A-Za-z]+|\d+|[^\W\d_A-Za-z][^\s\dA-Za-z!-/:-@\[-`{-~]*|[^\w\s]|_", re.UNICODE)


def estimate_model_tokens(text: str) -> int:
    """What a multilingual subword model (BGE-M3, e5) really makes of a text, for keeping within its input limit.
    estimate_tokens() counts words only and saw a third to a half of the tokens in tables, where names, numbers and
    separators are each several pieces. Measured on 2,558 passages of five libraries with BGE-M3's own tokenizer
    (2 Jan 2027): half of them within about 15%, 90% between 0.7 and 1.6 times the real count."""
    n = 2
    for w in _PIECE.findall(text or ""):
        if w.isdigit():
            n += (len(w) + 2) // 3
        elif w.isascii() and w.isalpha():
            n += 1 if len(w) <= 4 else 1 + (len(w) - 1) // 5
        else:
            n += (len(w) + 1) // 2
    return n


def devanagari_ratio(text: str) -> float:
    letters = [ch for ch in text or "" if ch.isalpha()]
    if not letters:
        return 0.0
    return sum(1 for ch in letters if "ऀ" <= ch <= "ॿ") / len(letters)


# Frequent Hindi function words and question words as typed in Roman script ("yojana ke liye kaise apply kare").
_ROMAN_HINDI = {
    "hai", "hain", "ka", "ki", "ke", "ko", "se", "mein", "me", "par", "aur", "ya", "kya", "kaise", "kab", "kahan",
    "kaun", "kitna", "kitne", "kitni", "liye", "lie", "nahi", "nahin", "hota", "hoti", "hote", "milega", "milegi",
    "karna", "kare", "karein", "kar", "batao", "bataiye", "chahiye", "wala", "wali", "yojana", "sarkar", "kaha",
    "kyun", "kyon", "jaankari", "jankari", "aavedan", "avedan", "patrata", "labh", "rajya",
}


def detect_language(text: str) -> str:
    """'hi' (Devanagari), 'hi-Latn' (Hindi typed in Roman script), 'en', or 'und' when there is too little text."""
    if devanagari_ratio(text) >= 0.3:
        return "hi"
    ws = [w.lower() for w in words(text)]
    if len(ws) < 2:
        return "und" if not ws else "en"
    hits = sum(1 for w in ws if w in _ROMAN_HINDI)
    return "hi-Latn" if hits / len(ws) >= 0.25 or hits >= 3 else "en"


def content_hash(text: str) -> str:
    return hashlib.sha256(normalize_text(text).lower().encode("utf-8")).hexdigest()


def _shingles(tokens: List[str], size: int = 3) -> Iterable[str]:
    if len(tokens) < size:
        yield " ".join(tokens)
        return
    for i in range(len(tokens) - size + 1):
        yield " ".join(tokens[i:i + size])


def simhash64(text: str) -> int:
    """64-bit SimHash over word 3-grams, returned as a signed int (fits Postgres bigint)."""
    tokens = [w.lower() for w in words(text)]
    if not tokens:
        return 0
    acc = [0] * 64
    for sh in _shingles(tokens):
        h = int.from_bytes(hashlib.blake2b(sh.encode("utf-8"), digest_size=8).digest(), "big")
        for bit in range(64):
            acc[bit] += 1 if (h >> bit) & 1 else -1
    value = sum(1 << bit for bit in range(64) if acc[bit] > 0)
    return value - (1 << 64) if value >= (1 << 63) else value


def hamming(a: int, b: int) -> int:
    return ((a ^ b) & ((1 << 64) - 1)).bit_count()


_SENTENCE_END = re.compile(r"(?<=[.!?।॥])\s+")   # includes the danda (।) and double danda (॥)


def split_sentences(text: str) -> List[str]:
    return [s.strip() for s in _SENTENCE_END.split(text or "") if s.strip()]
