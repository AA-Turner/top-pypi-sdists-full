# @scry.entry
# id: code.wake-briefing-file~b6a91bdc
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:wake-briefing"
#   - "wake-briefing"
#   - "briefing"
#   - "topic:wake-lifecycle"
#   - "wake-lifecycle"
#   - "topic:preserved-record"
#   - "preserved-record"
#   - "scope:runtime"
#   - "runtime"
# summary: >
#   Writes the briefing a wake hands its model to briefing.md in the
#   wake's folder, beside system-prompt.md (rule L26). Text blocks are
#   written whole and in order with a blank line between them; a block
#   that is not text is the one line "[block: <type>]". A later session
#   of the same wake keeps the earlier file as briefing.attempt-<N>.md,
#   N the number of the session that wrote it, as
#   transcript.attempt-<N>.jsonl does. A failed write prints one line
#   to stderr and the wake goes on. Also: briefing.md, what was a wake
#   told, planning pass section after the wake ended, write_briefing,
#   unit W, _briefing_stream.
# rationale: >
#   The briefing is the first message the model gets and neither
#   transcript.jsonl nor system-prompt.md holds it, so after a wake
#   ended what it was told could not be read (wake.md Entry 0018).
# applies: >
#   reading what a finished wake was told, changing how a wake sends its
#   briefing, adding a place where a wake starts its session again,
#   writing a reader of a wake folder
# seeded_questions:
#   - "Where is the briefing of a finished wake?"
#   - "What planning section did a wake get?"
#   - "What is briefing.attempt-1.md in a wake folder?"
#   - "wake briefing.md rule L26"
# @scry.entry.end
"""Keep the briefing a wake was started with (rule L26).

``briefing.md`` in the wake's folder holds the content of the briefing
message as it is handed to the model: the last session's, as
``transcript.jsonl`` does.  The briefing of session N, once session N+1
starts, is ``briefing.attempt-N.md``.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

FILE_NAME = "briefing.md"


def render(content) -> str:
    """The text of the file for a briefing's content: a list of content
    blocks, or a string."""
    if isinstance(content, str):
        return content
    parts = []
    for block in content:
        if block.get("type") == "text":
            parts.append(block.get("text", ""))
        else:
            parts.append(f"[block: {block.get('type')}]")
    return "\n\n".join(parts)


def write_briefing(folder: Path, content, attempt: int, wake_id: str) -> None:
    """Write session ``attempt``'s briefing (1 for a wake's first) to
    ``folder``, keeping the earlier session's file first.  Never raises.
    """
    problems = []
    try:
        path = folder / FILE_NAME
        if attempt > 1 and path.exists():
            kept = path.with_name(f"briefing.attempt-{attempt - 1}.md")
            try:
                # link refuses a name that exists: nothing is replaced.
                os.link(path, kept)
                path.unlink()
            except OSError as exc:
                problems.append(
                    f"the earlier briefing not kept as {kept.name} "
                    f"({type(exc).__name__}: {exc})"
                )
        # The same open as transcript.jsonl's, so the same mode.
        with path.open(
            "w", encoding="utf-8", errors="backslashreplace", newline=""
        ) as fh:
            fh.write(render(content))
    except Exception as exc:  # noqa: BLE001
        problems.append(
            f"{FILE_NAME} not written ({type(exc).__name__}: {exc})"
        )
    if problems:
        print(
            f"⚠️  wake {wake_id}: {'; '.join(problems)}".replace("\n", " "),
            file=sys.stderr,
            flush=True,
        )
