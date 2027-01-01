# @scry.entry
# id: code.voice-vocabulary~428924fb
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:voice", "voice", "topic:transcription", "transcription", "topic:keyterms", "keyterms", "scope:dashboard", "dashboard"]
# summary: >
#   Reads voice_vocabulary.txt, the one list of words the /voice and
#   /relay speech-to-text are biased toward. keyterms() is read at each
#   call start, so a new line needs no restart. Users of it: the
#   ElevenLabs agent's asr.keywords (voice_providers/elevenlabs.py),
#   Gemini Live's transcription_config.custom_vocabulary
#   (voice_providers/gemini_live.py), the phone live words token answer
#   (voice_scribe.py) and the /relay Scribe socket (relay_voice.py).
#   Also: keyterm loader, custom vocabulary, biasing, scry misheard.
# rationale: >
#   One list and one reader keep every transcriber on the same words
#   (originator directive 111f47de, 2026-12-26).
# applies: adding a transcriber path, changing the voice vocabulary limits
# seeded_questions:
#   - "How does each voice transcriber get the keyterm list?"
#   - "voice keyterms reader"
# @scry.entry.end
"""The words every transcriber of the originator's speech is biased toward."""
from __future__ import annotations

import logging
from pathlib import Path

_log = logging.getLogger(__name__)

PATH = Path(__file__).with_name("voice_vocabulary.txt")
# ElevenLabs realtime Scribe's limits, the narrowest of the transcribers
# (its keyterm guide, read 2026-12-26).
MAX_TERMS = 100
MAX_TERM_CHARS = 50
MAX_TOTAL_CHARS = 1000


def keyterms(path: Path | None = None) -> list[str]:
    """The list, in file order: comments, blanks, repeats and a term over
    the limits left out. An unreadable file gives [], so a call still
    starts."""
    try:
        text = (path or PATH).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        _log.warning("voice vocabulary not read: %s", exc)
        return []
    out: list[str] = []
    total = 0
    for line in text.splitlines():
        term = line.strip()
        if not term or term.startswith("#") or term in out:
            continue
        if len(term) > MAX_TERM_CHARS or total + len(term) > MAX_TOTAL_CHARS:
            _log.warning("voice vocabulary: term over the limit left out: %r", term[:60])
            continue
        out.append(term)
        total += len(term)
        if len(out) == MAX_TERMS:
            break
    return out
