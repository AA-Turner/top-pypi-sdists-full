"""Read-back of the person's cut corrections (VID1-02 spec section 6, Rule 27).

Two things come back to the next draft:

* **Suppressed filler words** for the recording's language: a word whose
  filler cut the person restored. One restore is enough (property b), and it
  applies to that word only. Re-cutting it later lifts the suppression
  (property f). Moving a filler cut's edge so it gives words back
  (``adjusted``, VID1-15) suppresses those words like a restore. The draft
  passes the list to the agent as "do not cut", and
  ``propose_video_cuts`` refuses a filler cut made only of such words, so the
  rule holds even when the model ignores the instruction.
* **Examples**: the most recent retake, false-start and own-cut corrections
  with their context, so the agent sees what this person keeps and removes.

Only ``user_override`` rows exist in ``video_cut_corrections``; engine and
agent cuts are never read as evidence (property d).
"""

from __future__ import annotations

from typing import Any

__all__ = ["correction_examples", "normalize_word", "suppressed_fillers"]


def normalize_word(word: str) -> str:
    """Case-folded letters and digits only, in any script (Rule 11)."""
    return "".join(ch for ch in str(word).casefold() if ch.isalnum())


async def suppressed_fillers(store: Any, language: str) -> set[str]:
    rows = await store.corrections(language=language)
    suppressed: set[str] = set()
    for row in reversed(rows):  # oldest first, so the latest action on a word wins
        if row.get("reason") != "filler":
            continue
        words = {normalize_word(w) for w in str(row.get("words") or "").split()}
        words.discard("")
        if row.get("action") in ("restored", "adjusted"):
            suppressed |= words
        elif row.get("action") == "recut":
            suppressed -= words
    return suppressed


async def correction_examples(store: Any, language: str, limit: int) -> list[dict[str, Any]]:
    """Recent corrections other than filler (those become the suppressed list),
    newest first, at most ``limit``."""
    out: list[dict[str, Any]] = []
    for row in await store.corrections(language=language):
        if row.get("reason") == "filler":
            continue
        out.append({"action": row["action"], "reason": row.get("reason"), "words": row["words"],
                    "context": row["context"]})
        if len(out) >= limit:
            break
    return out
