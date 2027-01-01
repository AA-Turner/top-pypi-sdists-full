# @scry.entry
# id: code.ask-ledger-snapshot~18ee47df
# kind: code
# status: active
# weight: 0.8
# tags: ["scope:runtime", "runtime", "topic:ask-ledger", "ask-ledger",
#        "topic:git", "git", "topic:snapshot", "snapshot",
#        "topic:preserved-record", "preserved-record", "topic:secrets",
#        "secrets"]
# summary: >
#   Commits the ask ledger to git on the same hourly step as the question
#   log (originator's answer ga to question 1066, 2026-12-26). The ledger
#   agent/runtime/state/ask-ledger.jsonl is not tracked itself: it grows
#   about 1 MB a day and GitHub refuses a push of a file over 100 MB. The
#   round copies its new lines into append-only parts of at most 2 MB,
#   agent/runtime/state/ask-ledger-parts/ask-ledger.NNNN.jsonl, and
#   commits those with the subject "chore(ask-ledger): snapshot". A secret
#   value or a string the privacy guard refuses is replaced in the copy,
#   never in the ledger. To restore the ledger: cat the parts in order.
#   A ledger that no longer starts with what the parts hold is a logged
#   failure and nothing is overwritten. Log:
#   agent/runtime/state/ask-ledger-snapshot.jsonl, read by reflect doctor.
#   Also: ask ledger commit, ask-ledger.jsonl backup, restore the ask
#   ledger, ask-ledger-parts, chore(ask-ledger) snapshot, question 1066,
#   redacted copy, is the ask ledger in git.
# rationale: >
#   The job store drops finished asks after 24 hours, so the ledger was
#   the one full copy of the originator's asks and replies, on one disk.
# applies: >
#   restoring the ask ledger, asking whether the ask ledger is in git,
#   debugging a missing or failed ask ledger snapshot, rewriting or
#   rotating ask-ledger.jsonl, changing what is redacted before commit
# seeded_questions:
#   - "Is the ask ledger committed to git?"
#   - "How do I restore ask-ledger.jsonl from git?"
#   - "Why does the ask ledger snapshot fail?"
#   - "ask ledger parts hourly commit"
# depends_on:
#   - "code.snapshot-commit~0dad621d"
#   - "code.voice-ask-ledger~7669f4c4"
# @scry.entry.end
"""Hourly snapshot commit of the ask ledger (question 1066).

The parts hold the ledger's lines in order.  A line once in a part is
never changed: each round only appends the ledger's new lines, so a
secret that was redacted stays redacted after it is rotated.

The ledger is read by its own path, not voice_ledger.ledger_file(),
which gives a process that does not own the live voice state a private
copy.

Restore: ``cat agent/runtime/state/ask-ledger-parts/*.jsonl``.
"""
from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

from agent.lib import secret_redact
from agent.runtime import record_commit as rc
from agent.runtime import snapshot_commit

LEDGER_REL = "agent/runtime/state/ask-ledger.jsonl"
PARTS_REL = "agent/runtime/state/ask-ledger-parts"
LOG_REL = "agent/runtime/state/ask-ledger-snapshot.jsonl"
SUBJECT = "chore(ask-ledger): snapshot"
PART_BYTES = 2 * 1024 * 1024
# What a redacted line holds in place of the string it lost.
_MARKERS = (b"[secret:", b"[redacted:")


def read_log(root: Path) -> list[dict[str, Any]]:
    return snapshot_commit.read_log(root, LOG_REL)


def part_paths(root: Path) -> list[Path]:
    return sorted((Path(root) / PARTS_REL).glob("ask-ledger.*.jsonl"))


def _lines(data: bytes) -> list[bytes]:
    """The whole lines of ``data``, newlines kept.  A line still being
    written has no newline yet and is left for the next round."""
    return [x + b"\n" for x in data.split(b"\n")[:-1]]


def _redacted(root: Path, lines: list[bytes], rec: dict) -> list[bytes]:
    """``lines`` with secret values and the privacy guard's strings (the
    ones the pre-commit hook would refuse) replaced."""
    if not lines:
        return []
    text = b"".join(lines).decode("utf-8", "surrogateescape")
    text, names = secret_redact.redact(text)
    needles, _state = rc.load_guard(root)
    if needles:
        def _sub(m: "re.Match") -> str:
            label = re.sub(r"[^\w .:/-]", "",
                           needles.get(m.group(0).lower(), ""))
            names.append(label)
            return f"[redacted:{label}]"

        longest = sorted(needles, key=len, reverse=True)
        text = re.sub("|".join(map(re.escape, longest)), _sub, text,
                      flags=re.IGNORECASE)
    if names:
        rec["redacted"] = sorted(set(names))
    return _lines(text.encode("utf-8", "surrogateescape"))


def _write(path: Path, data: bytes) -> None:
    # The temp file is outside the parts folder, so no commit can take it.
    tmp = path.parent.parent / f".{path.name}.tmp"
    tmp.write_bytes(data)
    os.replace(tmp, path)


def prepare(root: Path, rec: dict) -> list[str]:
    """Append the ledger's new lines to the parts; return every part."""
    root = Path(root)
    try:
        source = _lines((root / LEDGER_REL).read_bytes())
    except FileNotFoundError:
        source = []
    parts = part_paths(root)
    held = [_lines(p.read_bytes()) for p in parts]
    done = [line for part in held for line in part]
    if len(source) < len(done):
        raise RuntimeError(
            f"the ledger has {len(source)} lines and the parts hold "
            f"{len(done)}; nothing was overwritten")
    for i, (old, new) in enumerate(zip(done, source)):
        if old != new and not any(m in old for m in _MARKERS):
            raise RuntimeError(
                f"ledger line {i + 1} differs from the committed copy; "
                "nothing was overwritten")

    number = len(parts)
    current = b"".join(held[-1]) if held else b""
    write: dict[int, bytes] = {}
    for line in _redacted(root, source[len(done):], rec):
        if number == 0 or (current and len(current) + len(line) > PART_BYTES):
            number, current = number + 1, b""
        current += line
        write[number] = current
    folder = root / PARTS_REL
    if write:
        folder.mkdir(parents=True, exist_ok=True)
    for n, data in sorted(write.items()):
        _write(folder / f"ask-ledger.{n:04d}.jsonl", data)
    rec["lines"] = len(source)
    return [p.relative_to(root).as_posix() for p in part_paths(root)]


def run_round(root: Path, *, trigger: str = "cli",
              now: float | None = None) -> dict[str, Any]:
    """Run one snapshot round in root and return its log line."""
    return snapshot_commit.run_round(
        root, log_rel=LOG_REL, subject=SUBJECT, prepare=prepare,
        trigger=trigger, now=now)


def describe(rec: dict[str, Any]) -> str:
    return snapshot_commit.describe(rec, "ask ledger", "ask ledger")
