# <!-- @scry.entry
# id: code.lesson-retrieval-measure~bd58464f
# kind: code
# status: active
# weight: 0.6
# tags:
#   - "topic:lesson-retrieval"
#   - "lesson-retrieval"
#   - "topic:measurement"
#   - "measurement"
#   - "scope:runtime"
#   - "runtime"
# summary: >
#   Counts how many lessons injected into wake briefings the wake names
#   later, per retrieval path (planning-pass phrases or the cleaned
#   subject and summary query). Joins tracks/*/lessons-retrieval.jsonl
#   to each wake's transcript by wake id; --write appends per-wake
#   outcomes (named_later per id) to lessons-retrieval-outcomes.jsonl.
#   Target: 8.4% per path, three times the audit's 2.8%. Also: lesson
#   naming rate, injected lessons named later, retrieval precision,
#   python -m agent.runtime.lesson_retrieval_measure, planning vs clean.
# rationale: >
#   Originator request 603d7fb9 asks for both retrieval paths to be
#   compared by how often a wake uses the lessons it was shown.
# applies: >
#   measuring lesson retrieval after a change, comparing planning and
#   clean retrieval paths, checking whether wakes use briefing lessons
# implements: ["code.lesson-retrieval~4744ca4a"]
# seeded_questions:
#   - "How often do wakes name the lessons injected into their briefing?"
#   - "lesson retrieval named later rate per path"
#   - "How do I measure lesson retrieval quality?"
# @scry.entry.end -->
"""Count how many lessons injected into wake briefings the wake names later.

Usage:
    python -m agent.runtime.lesson_retrieval_measure --since 2026-12-18T20:00:00Z
        [--root <project root>] [--write] [--json]

Reads every ``agent/runtime/tracks/*/lessons-retrieval.jsonl`` line
written by ``lesson_retrieval.retrieve_for_messages`` at or after
``--since``.  Each line carries the wake id, so the wake's transcript is
``agent/runtime/wakes/<track>/<wake id>/transcript.jsonl``; no timing
join is needed.

A lesson is *named later* when its id, or its file path, appears in the
wake's own messages: the text and the tool inputs of every
AssistantMessage in the transcript.  The briefing is not in the
transcript, so what the wake was shown does not count.

Each injected lesson is counted under the path whose query found it
("planning": a planning-pass phrase; "clean": the subject and summary
query).  The report gives, per path, lessons injected, lessons named
later and the rate.  ``--write`` appends one outcome line per wake to
``tracks/<track>/lessons-retrieval-outcomes.jsonl`` with
``named_later`` per injected id.

Originator request 603d7fb9 (2026-12-18): the target is three times the
audit's 2.8%, so 8.4% or better on each path.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path

PATHS = ("planning", "clean")


def assistant_text(transcript: Path) -> str | None:
    """Text and tool inputs of the wake's AssistantMessages, or None."""
    try:
        fh = transcript.open(encoding="utf-8", errors="replace")
    except OSError:
        return None
    parts: list[str] = []
    with fh:
        for line in fh:
            if not line.startswith('{"type": "AssistantMessage"'):
                continue
            try:
                data = json.loads(line)["data"]
            except (ValueError, KeyError, TypeError):
                continue
            for block in data.get("content") or []:
                if not isinstance(block, dict):
                    continue
                if "text" in block and isinstance(block["text"], str):
                    parts.append(block["text"])
                if "input" in block:
                    parts.append(json.dumps(block["input"], ensure_ascii=False))
    return "\n".join(parts)


def named_later(ids: list[str], text: str, paths: dict[str, str]) -> dict[str, bool]:
    """{id: True when the id or its file path appears in ``text``}."""
    out: dict[str, bool] = {}
    for doc_id in ids:
        p = paths.get(doc_id) or ""
        out[doc_id] = doc_id in text or bool(p and p in text)
    return out


def _doc_paths(root: Path) -> dict[str, str]:
    from agent.lib.scry_path import resolve_project_db
    db = resolve_project_db(root)
    try:
        conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=5.0)
        try:
            return {
                i: p or "" for i, p in conn.execute(
                    "SELECT id, current_path FROM scry__doc "
                    "WHERE kind IN ('lesson', 'pattern')"
                )
            }
        finally:
            conn.close()
    except sqlite3.Error:
        return {}


def measure(root: Path, since: str, write: bool = False) -> dict:
    """Return the per-path counts (and per-wake outcomes) since ``since``."""
    tracks_dir = root / "agent" / "runtime" / "tracks"
    wakes_dir = root / "agent" / "runtime" / "wakes"
    paths = _doc_paths(root)
    totals = {p: {"injected": 0, "named": 0} for p in PATHS}
    wakes = {"retrievals": 0, "no_wake_id": 0, "no_transcript": 0,
             "measured": 0, "named_any": 0}
    outcomes: list[dict] = []
    for log in sorted(tracks_dir.glob("*/lessons-retrieval.jsonl")):
        if log.parent.is_symlink():  # counted under its new name
            continue
        track = log.parent.name
        for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            if str(rec.get("at", "")) < since or not rec.get("injected"):
                continue
            wakes["retrievals"] += 1
            wid = rec.get("wake_id") or ""
            if not wid:
                wakes["no_wake_id"] += 1
                continue
            text = assistant_text(wakes_dir / track / wid / "transcript.jsonl")
            if text is None:
                wakes["no_transcript"] += 1
                continue
            wakes["measured"] += 1
            ids = list(rec["injected"])
            named = named_later(ids, text, paths)
            sources = rec.get("sources") or {}
            for doc_id in ids:
                src = sources.get(doc_id) or "clean"
                bucket = totals.setdefault(src, {"injected": 0, "named": 0})
                bucket["injected"] += 1
                bucket["named"] += 1 if named[doc_id] else 0
            wakes["named_any"] += 1 if any(named.values()) else 0
            outcomes.append({
                "wake_id": wid, "track": track, "at": rec.get("at"),
                "planning_on": rec.get("planning_on"),
                "named_later": named, "sources": sources,
            })
    if write:
        _write_outcomes(tracks_dir, outcomes)
    for bucket in totals.values():
        n = bucket["injected"]
        bucket["rate"] = round(bucket["named"] / n, 4) if n else None
    return {"since": since, "paths": totals, "wakes": wakes,
            "outcomes": outcomes}


def _write_outcomes(tracks_dir: Path, outcomes: list[dict]) -> None:
    """Append outcomes not already written, per track."""
    by_track: dict[str, list[dict]] = {}
    for o in outcomes:
        by_track.setdefault(o["track"], []).append(o)
    for track, items in by_track.items():
        path = tracks_dir / track / "lessons-retrieval-outcomes.jsonl"
        done: set[tuple[str, str]] = set()
        if path.exists():
            for line in path.read_text(encoding="utf-8").splitlines():
                try:
                    r = json.loads(line)
                    done.add((r.get("wake_id", ""), r.get("at", "")))
                except ValueError:
                    pass
        with path.open("a", encoding="utf-8") as fh:
            for o in items:
                if (o["wake_id"], o["at"]) not in done:
                    fh.write(json.dumps(o, ensure_ascii=False) + "\n")


def _format(result: dict) -> str:
    w = result["wakes"]
    lines = [
        f"since {result['since']}: {w['retrievals']} retrievals, "
        f"{w['measured']} measured, {w['no_transcript']} without a "
        f"transcript, {w['no_wake_id']} without a wake id; "
        f"{w['named_any']} wakes named at least one injected lesson",
    ]
    for name, b in result["paths"].items():
        rate = "n/a" if b["rate"] is None else f"{b['rate'] * 100:.1f}%"
        lines.append(
            f"{name:9} injected {b['injected']:5}  named later "
            f"{b['named']:4}  rate {rate}  (target 8.4%)"
        )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--since", required=True,
                    help="UTC time, e.g. 2026-12-18T20:00:00Z")
    ap.add_argument("--root", default=None, help="project root")
    ap.add_argument("--write", action="store_true",
                    help="append per-wake outcomes to the tracks' "
                         "lessons-retrieval-outcomes.jsonl")
    ap.add_argument("--json", action="store_true", help="print JSON")
    args = ap.parse_args(argv)
    if args.root:
        root = Path(args.root)
    else:
        from agent.lib.root import resolve_project_root
        root = resolve_project_root()
    result = measure(root, args.since, write=args.write)
    if args.json:
        print(json.dumps({k: v for k, v in result.items() if k != "outcomes"},
                         indent=2))
    else:
        print(_format(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
