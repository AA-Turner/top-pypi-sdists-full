# @scry.entry
# id: code.voice-music-match~8c634baa
# kind: code
# status: active
# weight: 0.7
# tags:
#   - "topic:voice"
#   - "voice"
#   - "topic:music"
#   - "music"
#   - "topic:licence"
#   - "licence"
#   - "scope:dashboard"
#   - "dashboard"
# summary: >
#   Pure matching and licence rules for /voice named-piece music search
#   (unit M1 of design.voice-named-music~02b3c082). Normalises text
#   (accents, punctuation, number words, ordinals, roman numerals),
#   scores a candidate title against a query, enforces "composer and
#   work number must both match" (a No. 3 never answers a No. 2), filters
#   licences to public domain, CC0, CC BY and CC BY-SA, and splits a file
#   title into work key, movement number and performer so per-movement
#   files group into an ordered set. No network. Also: voice_music_match,
#   normalise_tokens, match_candidate, licence_label, split_title,
#   work number rule, licence filter, NC dropped, movement order.
# rationale: >
#   Keeps the matching rules testable without network fixtures and
#   separate from the provider code in voice_music_search.py.
# applies: >
#   changing how /voice music queries match recordings, adding a licence
#   to the allow list, debugging a wrong piece played
# seeded_questions:
#   - "Why did /voice play the wrong concerto?"
#   - "Which licences does /voice music allow?"
#   - "voice music work number matching rule"
# @scry.entry.end
"""Matching and licence rules for /voice named-piece music search."""
from __future__ import annotations

import re
import unicodedata
from difflib import SequenceMatcher
from typing import Optional

_NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11,
    "twelve": 12, "first": 1, "second": 2, "third": 3, "fourth": 4,
    "fifth": 5, "sixth": 6, "seventh": 7, "eighth": 8, "ninth": 9,
    "tenth": 10, "eleventh": 11, "twelfth": 12,
}
# "i" is left out: in a query it is the pronoun far more often.
_ROMAN = {"ii": 2, "iii": 3, "iv": 4, "v": 5, "vi": 6, "vii": 7,
          "viii": 8, "ix": 9, "x": 10, "xi": 11, "xii": 12}
_ORDINAL_RE = re.compile(r"^(\d+)(st|nd|rd|th)$")

# Words that say nothing about which piece is wanted.
_STOP = {
    "play", "please", "some", "the", "and", "put", "can", "you", "could",
    "want", "listen", "hear", "start", "music", "piece", "recording",
    "for", "with", "from", "this", "that", "something", "track",
}
WORK_TYPES = {
    "concerto", "symphony", "sonata", "quartet", "trio", "quintet",
    "prelude", "etude", "nocturne", "waltz", "mazurka", "polonaise",
    "ballade", "scherzo", "rhapsody", "variations", "suite", "overture",
    "fugue", "cantata", "mass", "requiem", "serenade", "impromptu",
    "fantasia", "fantasy", "partita", "invention", "seasons",
}
_NUMBER_MARKERS = {"no", "nr", "number", "num"} | WORK_TYPES
# Matched if present, but never required on their own.
_SOFT = WORK_TYPES | {
    "piano", "violin", "cello", "viola", "flute", "guitar", "organ",
    "harpsichord", "orchestra", "string", "strings", "major", "minor",
    "flat", "sharp", "opus", "op", "no", "nr", "number", "movement",
    "mvmt",
}
MIN_SCORE = 0.6


def _fold(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    return "".join(c for c in text if not unicodedata.combining(c)).lower()


def normalise_tokens(text: str) -> list:
    """Lower-case tokens with number words, ordinals and roman numerals
    (ii..xii) mapped to digit strings."""
    text = _fold(text)
    text = re.sub(r"(?<=[a-z])(?=\d)|(?<=\d)(?=[a-z])(?!st|nd|rd|th)", " ", text)
    out = []
    for tok in re.split(r"[^a-z0-9]+", text):
        if not tok:
            continue
        m = _ORDINAL_RE.match(tok)
        if m:
            tok = m.group(1)
        elif tok in _NUMBER_WORDS:
            tok = str(_NUMBER_WORDS[tok])
        elif tok in _ROMAN:
            tok = str(_ROMAN[tok])
        elif tok in ("number", "nr", "num", "nos"):
            tok = "no"
        if tok.isdigit():
            tok = str(int(tok))
        out.append(tok)
    return out


def content_tokens(tokens: list) -> list:
    """Tokens that say something about the piece (no stop words, no
    one- or two-letter words except numbers)."""
    return [t for t in tokens
            if t.isdigit() or (len(t) > 2 and t not in _STOP)]


def work_numbers(tokens: list) -> set:
    """Numbers that directly follow "no", "number" or a work type."""
    nums = set()
    for prev, tok in zip(tokens, tokens[1:]):
        if tok.isdigit() and prev in _NUMBER_MARKERS:
            nums.add(int(tok))
    return nums


# Words that ask for music without naming any: "one more music thing",
# "another one", "something like that", "play something". A query made
# only of these (and the stop words) is a vague request, not a title.
_VAGUE = {
    "more", "another", "other", "next", "again", "else", "different",
    "new", "same", "similar", "like", "thing", "things", "stuff", "song",
    "songs", "tune", "tunes", "one", "ones", "anything", "something",
    "any", "bit", "little", "maybe", "just", "try", "kind", "sort", "type",
    "hey", "okay", "playing", "trying", "putting", "listening", "give",
}
_VAGUE_MORE = {"more", "another", "other", "next", "again", "else"}


def is_generic_query(query: str) -> bool:
    """True for "some music", "something calm", "one more music thing",
    "another one" and the like: a request for music with no title in
    it, which must never be searched as a title."""
    generic = {"calm", "relaxing", "ambient", "background", "quiet",
               "instrumental", "chill", "soft", "anything", "nice"}
    toks = content_tokens(normalise_tokens(query))
    # "one" normalises to "1": it is filler only beside "more",
    # "another", "next" and the like ("one more"), never in "Symphony 1".
    if any(t in _VAGUE_MORE for t in toks):
        toks = [t for t in toks if t != "1"]
    return all(t in generic or t in _VAGUE for t in toks)


def _token_score(tok: str, cand: set) -> float:
    if tok in cand:
        return 1.0
    if len(tok) >= 5 and not tok.isdigit():
        for c in cand:
            if len(c) >= 5 and SequenceMatcher(None, tok, c).ratio() >= 0.8:
                return 0.9
    return 0.0


def match_candidate(query: str, title: str) -> dict:
    """Score title against query.

    Returns {"ok": bool, "score": float, "reason": str}. reason is
    "different_work_number" when names match but the number does not;
    near misses are built from those.
    """
    q = content_tokens(normalise_tokens(query))
    c_tokens = normalise_tokens(title)
    cand = set(c_tokens)
    if not q:
        return {"ok": False, "score": 0.0, "reason": "empty_query"}
    scores = {t: _token_score(t, cand) for t in q}
    score = sum(scores.values()) / len(q)
    names = [t for t in q if not t.isdigit() and t not in _SOFT]
    if any(scores[t] == 0.0 for t in names):
        return {"ok": False, "score": score, "reason": "name_mismatch"}
    q_types = {t for t in q if t in WORK_TYPES}
    if q_types and not (q_types & cand):
        return {"ok": False, "score": score, "reason": "work_type_mismatch"}
    q_nums = {int(t) for t in q if t.isdigit()}
    if q_nums:
        c_work = work_numbers(c_tokens)
        c_all = {int(t) for t in c_tokens if t.isdigit()}
        if (c_work and not (c_work & q_nums)) or (not c_work and not (c_all & q_nums)):
            return {"ok": False, "score": score, "reason": "different_work_number"}
    if score < MIN_SCORE:
        return {"ok": False, "score": score, "reason": "low_score"}
    return {"ok": True, "score": score, "reason": "match"}


def licence_label(raw: Optional[str]) -> Optional[str]:
    """Display label for an allowed licence, or None when the licence is
    missing or not allowed (NC, ND, all rights reserved, unknown).

    Takes a Commons LicenseShortName ("CC BY-SA 4.0", "Public domain")
    or an Archive licenseurl.
    """
    if not raw:
        return None
    s = raw.strip().lower()
    if re.search(r"(^|[^a-z])(nc|nd)([^a-z]|$)", s) or "noncommercial" in s \
            or "noderiv" in s:
        return None
    if "publicdomain/zero" in s or "cc0" in s or "cc-zero" in s:
        return "CC0"
    if "publicdomain/mark" in s or "public domain" in s or s == "pd" \
            or s.startswith("pd-"):
        return "Public domain"
    m = re.search(r"licenses/(by-sa|by)/(\d\.\d)?", s)
    if m:
        kind = "CC BY-SA" if m.group(1) == "by-sa" else "CC BY"
        return f"{kind} {m.group(2)}" if m.group(2) else kind
    m = re.match(r"cc[ -](by-sa|by)\b(.*)$", s)
    if m:
        kind = "CC BY-SA" if m.group(1) == "by-sa" else "CC BY"
        rest = m.group(2).strip()
        return f"{kind} {rest}" if rest else kind
    return None


_MOVEMENT_HEAD_RE = re.compile(
    r"^\s*((?:x{0,1}(?:ix|iv|v?i{1,3}|v|x))|\d{1,2})\s*[.)]\s+", re.I)
_ORD_MOVEMENT_RE = re.compile(r"(\d{1,2})(?:st|nd|rd|th)\s+(?:movement|mvmt)", re.I)
_PAREN_RE = re.compile(r"\(([^)]*)\)")
_ROMAN_ALL = {"i": 1, **_ROMAN}


def _movement_number(segment: str) -> Optional[int]:
    m = _MOVEMENT_HEAD_RE.match(segment)
    if m:
        head = m.group(1).lower()
        return int(head) if head.isdigit() else _ROMAN_ALL.get(head)
    m = _ORD_MOVEMENT_RE.search(segment)
    return int(m.group(1)) if m else None


def split_title(title: str) -> dict:
    """Split a file title into {work_key, work_text, movement, performer}.

    "Sergei Rachmaninoff - piano concerto no. 2 ... - ii. adagio" gives
    movement 2. "Concerto 1 in F sharp minor, 3rd movement" gives 3.
    A parenthetical in the movement part is taken as the performer.
    """
    base = re.sub(r"^file:", "", title.strip(), flags=re.I)
    base = re.sub(r"\.[a-z0-9]{2,5}$", "", base, flags=re.I)
    segments = [s.strip() for s in base.split(" - ") if s.strip()]
    movement, performer, keep = None, "", []
    for seg in segments:
        parts = [seg]
        if movement is None and "," in seg and _ORD_MOVEMENT_RE.search(seg):
            parts = [p.strip() for p in seg.rsplit(",", 1)]
        for part in parts:
            num = _movement_number(part) if movement is None else None
            if num is not None:
                movement = num
                paren = _PAREN_RE.search(part)
                performer = paren.group(1).strip() if paren else ""
            else:
                keep.append(part)
    work_text = " - ".join(keep)
    key = " ".join(normalise_tokens(work_text))
    return {"work_key": key, "work_text": work_text, "movement": movement,
            "performer": performer}
