# @scry.entry
# id: code.voice-ask-dedupe~a445cb5b
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:voice"
#   - "voice"
#   - "topic:voice-asks"
#   - "voice-asks"
#   - "topic:duplicate-ask"
#   - "duplicate-ask"
#   - "scope:runtime"
#   - "runtime"
# summary: >
#   Finds the earlier ask that a new ask_reflect or add_to_reflect_ask
#   call repeats, so the Overseer saying the same request twice starts
#   one fork, not two. find_duplicate() looks at the jobs (asks and
#   addenda) of the same voice session started within DUPLICATE_WINDOW_S
#   (120 s; SHORT_WINDOW_S, 30 s, for a request of fewer than
#   SHORT_WORDS words, which must match exactly) and compares words
#   with the "The originator says:" lead removed. A request is a repeat
#   when 85 percent of its words, or 85 percent of the earlier
#   request's words, are found in order in the other. When the new
#   request is the longer one, the words it adds come back as `extra`
#   so the caller files them as an addendum. The check crosses the ask
#   and addendum paths, which the old 30 s check did not. Also:
#   duplicate ask, same ask twice, ask_reflect twice, Overseer repeats a
#   tool call, double handoff, dedupe window, DUPLICATE_WINDOW_S, 120 s,
#   find_duplicate, near-duplicate ask, extra words addendum.
# rationale: >
#   On 2026-12-20 11 of 271 asks were sent twice (or three times) by the
#   Overseer, each with its own fork and result, so the originator heard
#   each answer twice. The old check only matched identical text within
#   30 s inside one path, so an ask followed by an addendum with the same
#   words, a repeat 79 s later and a repeat that added a sentence all
#   got through.
# applies: >
#   changing how a repeated ask_reflect or add_to_reflect_ask is handled,
#   changing the duplicate window, adding a smarter router for repeated
#   asks, debugging two forks for one request
# seeded_questions:
#   - "Why did the Overseer send the same ask twice?"
#   - "What window does the duplicate ask check use?"
#   - "Where is the duplicate ask check?"
#   - "find_duplicate voice ask"
# depends_on: ["code.voice-server-tools~53322812"]
# @scry.entry.end
"""Duplicate asks: the earlier ask a repeated request belongs to."""
from __future__ import annotations

import re
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from difflib import SequenceMatcher
from typing import Iterable, Optional

# A repeat inside this time of the first is one ask.
DUPLICATE_WINDOW_S = 120.0
# A request this short ("Send it.") may be said twice on purpose, so it
# is only a repeat inside this time, and only when the words are the same.
SHORT_WINDOW_S = 30.0
SHORT_WORDS = 6
# Share of one request's words found in order in the other.
COVERAGE = 0.85
# Words a longer repeat adds are an addendum only when they are at
# least this many characters.
EXTRA_MIN_CHARS = 25

# Jobs in these states did not carry the request out, so asking again is
# not a repeat.
_NOT_A_REPEAT = ("cancelled", "error", "timeout", "turn_limit")
_LEAD = re.compile(r"^\s*the originator\s+(?:says|asks)\s*:\s*", re.I)


@dataclass
class Match:
    """The earlier job a request repeats."""
    job: dict            # the earlier ask or addendum
    root_id: str         # the ask it belongs to
    extra: str           # words the new request adds, "" when none


def _ts(iso) -> float:
    try:
        return datetime.strptime(str(iso), "%Y-%m-%dT%H:%M:%SZ").replace(
            tzinfo=timezone.utc).timestamp()
    except ValueError:
        return 0.0


def _words(text: str) -> list[str]:
    return str(text or "").split()


def _keys(words: Iterable[str]) -> list[str]:
    return [re.sub(r"\W", "", w.lower()) for w in words]


def _body(text: str) -> str:
    return _LEAD.sub("", str(text or ""), count=1)


def _compare(old: str, new: str) -> Optional[str]:
    """None when ``new`` is not a repeat of ``old``; else the words
    ``new`` adds (""), which ``new`` carries only when it extends ``old``."""
    old_words, new_words = _words(_body(old)), _words(_body(new))
    ok, nk = _keys(old_words), _keys(new_words)
    if not ok or not nk:
        return None
    if ok == nk:
        return ""
    if min(len(ok), len(nk)) < SHORT_WORDS:
        return None
    blocks = SequenceMatcher(None, ok, nk, autojunk=False).get_matching_blocks()
    matched = sum(b.size for b in blocks)
    in_new, in_old = matched / len(nk), matched / len(ok)
    if in_new < COVERAGE and in_old < COVERAGE:
        return None
    if in_old < COVERAGE:
        return ""            # the new request is a shorter form of the old
    seen = set()
    for b in blocks:
        seen.update(range(b.b, b.b + b.size))
    extra = " ".join(w for i, w in enumerate(new_words) if i not in seen)
    return extra if len(extra) >= EXTRA_MIN_CHARS else ""


def find_duplicate(jobs: Iterable[dict], voice_session_id: str, text: str,
                   now: Optional[float] = None) -> Optional[Match]:
    """The job of this voice session that ``text`` repeats, or None.

    ``jobs`` are the asks and addenda in the store. The repeat that
    leaves the fewest added words wins, then the newest. A job that was cancelled or failed is not a repeat."""
    if not voice_session_id or not str(text or "").strip():
        return None
    now = time.time() if now is None else now
    n_words = len(_words(_body(text)))
    window = SHORT_WINDOW_S if n_words < SHORT_WORDS else DUPLICATE_WINDOW_S
    jobs = list(jobs)
    best = None
    for job in jobs:
        if (job.get("voice_session_id") != voice_session_id
                or job.get("status") in _NOT_A_REPEAT):
            continue
        age = now - _ts(job.get("started_at"))
        if age > window or age < -5:
            continue
        extra = _compare(job.get("text") or "", text)
        if extra is None:
            continue
        if best is None or (len(extra), -_ts(job.get("started_at"))) < (
                len(best.extra), -_ts(best.job.get("started_at"))):
            best = Match(job=job, root_id=job.get("parent") or job["job_id"],
                         extra=extra)
    if best is not None and best.extra:
        # Words an addendum of that ask already carries are not new again.
        for job in jobs:
            if (job.get("parent") == best.root_id
                    and job.get("voice_session_id") == voice_session_id
                    and job.get("status") not in _NOT_A_REPEAT
                    and _compare(job.get("text") or "", best.extra) is not None):
                best.extra = ""
                break
    return best


def exact_forced_repeat(jobs: Iterable[dict], voice_session_id: str,
                        text: str, now: Optional[float] = None
                        ) -> Optional[dict]:
    """The ask forced new with these very words inside SHORT_WINDOW_S, or
    None: a forced request sent twice starts one ask. Addenda and asks
    that were not forced never count."""
    now = time.time() if now is None else now
    keys = _keys(_words(_body(text)))
    for job in jobs:
        if (not job.get("forced_new") or job.get("parent")
                or job.get("voice_session_id") != voice_session_id
                or job.get("status") in _NOT_A_REPEAT):
            continue
        if (-5 <= now - _ts(job.get("started_at")) <= SHORT_WINDOW_S
                and _keys(_words(_body(job.get("text") or ""))) == keys):
            return job
    return None
