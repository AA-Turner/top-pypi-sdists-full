# <!-- @scry.entry
# id: code.track-holder-resolution~7bd8c0d8
# kind: code
# status: active
# weight: 0.7
# tags:
#   - "scope:runtime"
#   - "runtime"
#   - "topic:instances"
#   - "instances"
#   - "topic:followup"
#   - "followup"
#   - "topic:holder-resolution"
#   - "holder-resolution"
# summary: >
#   Holder resolution shared by the dispatcher (routing rule 3) and the
#   benchmark lifecycle reconciler: which followup was minted from which
#   message (followup_source_stem) and every file by which an instance
#   holds work (held_work_files). Moved out of dispatch.py unchanged so
#   the reconciler does not import the dispatcher. Also: _followup_source_stem,
#   _held_work_files, STEM_TS_RE, msg_id frontmatter, routing rule 3,
#   who holds which message, .routing-n0, .instances followup.
# rationale: >
#   design.benchmark-lifecycle-loop~4ff27575 section 6: routing and
#   benchmarks must agree on who holds work, so both ask one module.
# applies: >
#   finding which followup names a message, deciding which instance holds
#   work, reconciling deliverable lifecycle state, changing routing rule 3
# seeded_questions:
#   - "Which followup was minted from this inbox message?"
#   - "followup_source_stem msg_id"
#   - "Where do held work files live for instance n?"
# @scry.entry.end -->
"""Holder resolution: which message a followup came from, and who holds work.

Shared by agent/runtime/dispatch.py (routing rule 3),
agent/runtime/benchmark/bmk2_reconcile.py and
agent/runtime/benchmark/bmk5_attribution.py. Pure filesystem reads.
"""
from __future__ import annotations

import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# A message-file stem starts with an ISO timestamp, dashes in the time part:
# 2026-12-16T23-36-45Z-<slug>.  A BOOT-minted followup is named
# {boot timestamp}-{message stem}, i.e. two timestamps.
STEM_TS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}-\d{2}-\d{2}Z-")


def followup_source_stem(fup: Path) -> str | None:
    """Stem of the message a followup was minted from, or None.

    Prefers the `msg_id:` that BOOT writes into the followup's frontmatter.
    Falls back to stripping the leading boot timestamp, but only when what
    remains is itself a timestamped message stem: a self-filed followup
    (`{ts}-{slug}`) has no source message, and its bare slug would match
    far too much text.
    """
    try:
        with open(fup, encoding="utf-8", errors="replace") as f:
            head = f.read(2048)
    except OSError:
        head = ""
    return source_stem_from_head(fup.stem, head)


def source_stem_from_head(file_stem: str, head: str) -> str | None:
    """followup_source_stem for a file already read: its stem and first 2 KB."""
    head = head[:2048]
    if head.startswith("---"):
        for line in head.splitlines()[1:40]:
            if line.strip() == "---":
                break
            if line.startswith("msg_id:"):
                val = line.split(":", 1)[1].strip().strip("'\"")
                if STEM_TS_RE.match(val):
                    return val
    m = STEM_TS_RE.match(file_stem)
    if m:
        rest = file_stem[m.end():]
        if STEM_TS_RE.match(rest):
            return rest
    return None


def followup_names(source_stem: str | None, text: str, stem: str, name: str = "") -> bool:
    """Whether a followup names the message with file stem ``stem``.

    The one definition of "names" (design.benchmark-lifecycle-loop~4ff27575
    section 3), shared by the lifecycle reconciler and cost attribution:
    a BOOT followup names the message it was minted from; a self-filed
    followup (no source stem) names any message whose stem is in its text.
    A followup whose file name ``name`` is the message's own file name names
    it: a session parked the message by moving the file into followup/, so
    it has no `msg_id:` and no consumed copy (question 931).
    """
    if name and name == f"{stem}.md":
        return True
    if source_stem is not None:
        return source_stem == stem
    return bool(stem) and stem in text


_DASH_TS_RE = re.compile(
    r"^(\d{4}-\d{2}-\d{2})T(\d{2})-(\d{2})-(\d{2})(Z|[+-]\d{2}:?\d{2})?$"
)


def normalize_ts(ts: Any) -> str | None:
    """ISO UTC with colons. Accepts the dashed file-name form too."""
    if ts is None:
        return None
    s = str(ts).strip().strip("'\"")
    if not s or s == "null":
        return None
    m = _DASH_TS_RE.match(s)
    if m:
        s = f"{m.group(1)}T{m.group(2)}:{m.group(3)}:{m.group(4)}{m.group(5) or 'Z'}"
    try:
        dt = datetime.fromisoformat(s[:-1] + "+00:00" if s.endswith("Z") else s)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def first_frontmatter(text: str) -> dict[str, str]:
    """Top-level keys of a file's first ``---`` frontmatter block, as strings."""
    out: dict[str, str] = {}
    if not text.startswith("---"):
        return out
    for line in text.splitlines()[1:60]:
        if line.strip() == "---":
            break
        if ":" in line and not line.startswith((" ", "\t")):
            k, v = line.split(":", 1)
            out[k.strip()] = v.strip()
    return out


def held_work_files(
    track_dir: Path, max_instances: int
) -> list[tuple[int, Path, bool]]:
    """Every file by which an instance holds work: (n, path, is_followup).

    Per design.synthetic-track-instances~e05399ab "Rule 3 in full":
      n=0:  followup/*.md, followup/blocked-on-trigger/*.md,
            inbox/.routing-n0/*.md
      n>=1: .instances/{n}/followup/*.md, .../blocked-on-trigger/*.md,
            .instances/{n}/inbox/*.md
    Only .md files directly in those directories count; .completed/ and
    .consumed/ never do.

    Every numbered instance directory on disk is read, also one at or
    above ``max_instances``: the number bounds where new work goes, not
    who holds work (same design, "An instance at or above
    max_instances"). ``max_instances`` is kept in the signature for the
    callers and no longer bounds the scan.
    """
    out: list[tuple[int, Path, bool]] = []
    for n, base in holder_bases(track_dir):
        inbox = base / "inbox" / ".routing-n0" if n == 0 else base / "inbox"
        for d, is_fup in (
            (base / "followup", True),
            (base / "followup" / "blocked-on-trigger", True),
            (inbox, False),
        ):
            if not d.is_dir():
                continue
            for p in d.glob("*.md"):
                if p.is_file():
                    out.append((n, p, is_fup))
    return out


def holder_bases(track_dir: Path) -> list[tuple[int, Path]]:
    """(n, base dir) for n=0 and every numbered .instances/<n>/ on disk.

    It does not stop at max_instances: an instance directory left over
    from a higher setting can still hold followups and consumed mail.
    Instances come back in number order.
    """
    out: list[tuple[int, Path]] = [(0, track_dir)]
    inst = track_dir / ".instances"
    if inst.is_dir():
        try:
            entries = list(inst.iterdir())
        except OSError:
            entries = []
        out.extend(sorted(
            ((int(d.name), d) for d in entries
             if d.is_dir() and d.name.isdigit() and int(d.name) >= 1),
            key=lambda pair: pair[0],
        ))
    return out


def running_instances(track_dir: Path) -> dict[int, int]:
    """{instance: mtime_ns of its wake.lock} for each instance whose lock
    is not empty. Read with stat; the lock is not opened."""
    out: dict[int, int] = {}
    for n, base in holder_bases(track_dir):
        try:
            st = os.stat(base / "wake.lock")
        except OSError:
            continue
        if st.st_size > 0:
            out[n] = st.st_mtime_ns
    return out
