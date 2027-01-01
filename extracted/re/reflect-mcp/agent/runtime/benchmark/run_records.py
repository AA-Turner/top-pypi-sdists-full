# @scry.entry
# id: code.benchmark-run-records~ad3dd27f
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:benchmarks"
#   - "benchmarks"
#   - "topic:benchmark-run"
#   - "benchmark-run"
#   - "scope:substrate"
#   - "substrate"
#   - "S-BMK6"
# summary: >
#   The record of each benchmark run: one JSON line per benchmark item per
#   run in agent/runtime/benchmark-runs/run-records.jsonl, a committed file
#   that the Benchmarks page reads directly (no scry row needed, so a scry
#   restore cannot lose it). A line holds the item (slug and spec id), the
#   model, the reflect version and commit, pass or fail, cost in USD,
#   turns, wall minutes of the item's wakes, the run id, the date, where
#   the line came from (controller or import) and notes. The run
#   controller appends one per item after copy-back
#   (records_from_wakes_tsv); `reflect benchmark import-run` makes one
#   from a run folder written by hand (record_from_run_dir). Reading keeps
#   the last line for each (run_id, item). Also: run-records.jsonl,
#   benchmark run record, append_record, read_records,
#   record_from_run_dir, records_from_wakes_tsv, import 2026-12-17 runs,
#   hello-world gate-status-yaml, Benchmarks page runs table, pass fail
#   cost turns minutes, turn-budget.json, last-wake.timestamp.
# rationale: >
#   Two benchmark runs passed on 2026-12-17 and the Benchmarks page said
#   "No benchmark runs recorded yet", because the page only counted scry
#   deliverable rows stamped with a benchmark_id and the runs bypassed
#   the controller. A plain committed file per run item gives the page
#   something to read that does not depend on a stamp or a scry row
#   (originator answer va to question 80, 2026-12-18).
# applies: >
#   recording a benchmark run, importing a run done by hand, showing runs
#   on the Benchmarks page, rebuilding the benchmarks matrix
# seeded_questions:
#   - "Where are benchmark run results recorded?"
#   - "How does the Benchmarks page know which runs passed?"
#   - "How do I import a benchmark run folder into the records?"
#   - "run-records.jsonl format"
#   - "benchmark run record model version cost turns minutes"
# @scry.entry.end
"""Benchmark run records: one JSON line per item per run.

File: agent/runtime/benchmark-runs/run-records.jsonl (committed).

A record:
    run_id, item, item_spec_id, model, reflect_version, reflect_commit,
    passed (bool), cost_usd, turns, minutes, date (YYYY-MM-DD),
    source ("controller" | "import"), recorded_at, notes,
    deliverable_id (optional)

Advanced (rebuild) items add, all optional (design.advanced-benchmark-
suite~c41949b3, 6.1): suite ("advanced"), spec_hash, grader_version,
gates ({"G1": bool, ...}), score, score_scripted, score_model (0-100 or
null), flags, web_calls, web_lookups, g4_matches, anomalies, web_policy
("open" | "banned"), grade_path, timed_out, capped, error, error_detail.
"""
from __future__ import annotations

import csv
import datetime as dt
import fcntl
import json
import os
from pathlib import Path
from typing import Any, Iterable

RECORDS_REL = "agent/runtime/benchmark-runs/run-records.jsonl"
REQUIRED = ("run_id", "item", "model", "reflect_version", "passed",
            "cost_usd", "turns", "minutes", "date")
FIELDS = REQUIRED + ("item_spec_id", "reflect_commit", "source",
                     "recorded_at", "notes", "deliverable_id")
# Advanced items (design 6.1). Optional, so S-BMK records stay valid.
ADVANCED_FIELDS = ("suite", "spec_hash", "grader_version", "gates", "score",
                   "score_scripted", "score_model", "flags", "web_calls",
                   "web_lookups", "g4_matches", "anomalies", "web_policy",
                   "grade_path", "timed_out", "capped", "error", "error_detail")
WEB_POLICIES = ("open", "banned")
# A record with one of these flags is kept but left out of score
# comparisons (design 3.4, 3.5; architect addendum 5725abf0).
UNCOMPARABLE_FLAGS = ("grader_drift", "uncalibrated")
PASS_MARK = "PASS_CHECK_OK"


class RecordError(ValueError):
    """A record that lacks a required field or has a wrong type."""


def records_path(project_root: Path) -> Path:
    return Path(project_root) / RECORDS_REL


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def validate(rec: dict[str, Any]) -> dict[str, Any]:
    """Return a clean copy of rec, or raise RecordError."""
    missing = [k for k in REQUIRED if rec.get(k) in (None, "")]
    if missing:
        raise RecordError(f"run record lacks {', '.join(missing)}")
    if not isinstance(rec["passed"], bool):
        raise RecordError("run record 'passed' must be true or false")
    out: dict[str, Any] = {}
    for k in FIELDS:
        if k in rec and rec[k] is not None:
            out[k] = rec[k]
    _validate_advanced(rec, out)
    for k in ("cost_usd", "minutes"):
        out[k] = round(float(out[k]), 4)
    out["turns"] = int(out["turns"])
    try:
        dt.date.fromisoformat(str(out["date"]))
    except ValueError as exc:
        raise RecordError(f"run record date {out['date']!r} is not YYYY-MM-DD") from exc
    out.setdefault("recorded_at", _now())
    out.setdefault("source", "controller")
    return out


def _validate_advanced(rec: dict[str, Any], out: dict[str, Any]) -> None:
    """Copy and type-check the advanced fields. The score fields keep an
    explicit null (it says a gate failed or stage 2 was skipped)."""
    for k in ADVANCED_FIELDS:
        if k not in rec:
            continue
        v = rec[k]
        if k in ("score", "score_scripted", "score_model"):
            if v is not None:
                v = round(float(v), 2)
                if not 0 <= v <= 100:
                    raise RecordError(f"run record {k} {v} is outside 0-100")
            out[k] = v
            continue
        if v is None:
            continue
        if k in ("web_calls", "web_lookups"):
            v = int(v)
        elif k in ("timed_out", "capped"):
            if not isinstance(v, bool):
                raise RecordError(f"run record {k!r} must be true or false")
        elif k in ("flags", "anomalies", "g4_matches"):
            if not isinstance(v, list):
                raise RecordError(f"run record {k!r} must be a list")
        elif k == "gates":
            if not isinstance(v, dict) or not all(isinstance(x, bool) for x in v.values()):
                raise RecordError("run record 'gates' must map gate ids to true or false")
        elif k == "web_policy" and v not in WEB_POLICIES:
            raise RecordError(f"run record web_policy {v!r} is not one of {WEB_POLICIES}")
        out[k] = v


def comparable(rec: dict[str, Any]) -> bool:
    """Whether an advanced record's score may be compared with others:
    no error, a score, and no grader_drift or uncalibrated flag."""
    if rec.get("error") or rec.get("score") is None:
        return False
    return not any(f in UNCOMPARABLE_FLAGS for f in rec.get("flags") or [])


def append_record(project_root: Path, rec: dict[str, Any]) -> dict[str, Any]:
    """Validate rec and append it as one line, under an exclusive lock."""
    clean = validate(rec)
    path = records_path(project_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(clean, sort_keys=True) + "\n"
    with open(path, "a", encoding="utf-8") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        try:
            fh.write(line)
            fh.flush()
            os.fsync(fh.fileno())
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)
    return clean


def read_records(project_root: Path) -> list[dict[str, Any]]:
    """Every valid record, the last line winning for each (run_id, item).

    A line that is not JSON or fails validation is skipped. Newest date
    first, then run id.
    """
    path = records_path(project_root)
    if not path.is_file():
        return []
    latest: dict[tuple[str, str], dict[str, Any]] = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        if not raw.strip():
            continue
        try:
            rec = validate(json.loads(raw))
        except (ValueError, TypeError, RecordError):
            continue
        latest[(str(rec["run_id"]), str(rec["item"]))] = rec
    return sorted(latest.values(),
                  key=lambda r: (str(r["date"]), str(r["run_id"]), str(r["item"])),
                  reverse=True)


# ---------------------------------------------------------------------------
# Building records from run files
# ---------------------------------------------------------------------------


def _read_tsv(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        return []
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def _float(v: Any) -> float | None:
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def records_from_wakes_tsv(
    wakes_tsv: Path, *, track: str, since: float, until: float,
) -> dict[str, Any]:
    """Sum the wakes of one track that started in [since, until].

    Returns cost_usd, turns, minutes, and the model and reflect version
    of the costliest wake (blank when no wake matched). Used by the run
    controller on the box's copied-back wakes.tsv.
    """
    cost = 0.0
    turns = 0
    secs = 0.0
    top: tuple[float, str, str] = (-1.0, "", "")
    matched = 0
    for row in _read_tsv(wakes_tsv):
        if row.get("track") != track:
            continue
        start, end = _float(row.get("started_at")), _float(row.get("ended_at"))
        if start is None or not (since <= start <= until):
            continue
        matched += 1
        c = _float(row.get("cost_usd")) or 0.0
        cost += c
        turns += int(_float(row.get("num_turns")) or 0)
        if end is not None and end >= start:
            secs += end - start
        if c > top[0]:
            top = (c, row.get("model") or "", row.get("reflect_version_tag") or "")
    return {"wakes": matched, "cost_usd": cost, "turns": turns,
            "minutes": secs / 60.0, "model": top[1], "reflect_version": top[2]}


def _transcript_model(run_dir: Path) -> str:
    """The model named by the assistant messages of the run's transcripts."""
    models: dict[str, int] = {}
    for t in sorted(run_dir.glob("wakes/*/*/transcript.jsonl")):
        for raw in t.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                o = json.loads(raw)
            except ValueError:
                continue
            if o.get("type") != "AssistantMessage":
                continue
            m = (o.get("data") or {}).get("model")
            if m and m != "<synthetic>":
                models[m] = models.get(m, 0) + 1
    return max(models, key=models.get) if models else ""


def record_from_run_dir(
    run_dir: Path, *, item: str, item_spec_id: str = "",
    passed: bool | None = None, reflect_version: str = "",
    reflect_commit: str = "", model: str = "", notes: str = "",
) -> dict[str, Any]:
    """Build a record from a run folder copied back from a box.

    Reads, in order of trust:
      cost and turns: track-*/turn-budget.json, else wakes.tsv sums;
      minutes: track-*/last-wake-start.timestamp to last-wake.timestamp
        (the wake that did the work), else wakes.tsv sums;
      model: wakes.tsv, else the transcripts' assistant messages;
      reflect version: wakes.tsv reflect_version_tag (an argument wins);
      passed: pass-check-output.txt holds PASS_CHECK_OK (an argument wins).
    Raises RecordError when a required value cannot be found.
    """
    run_dir = Path(run_dir)
    tsv = _read_tsv(run_dir / "wakes.tsv")
    tracks = sorted(run_dir.glob("track-*"))
    cost = turns = minutes = None
    for tdir in tracks:
        budget = tdir / "turn-budget.json"
        if budget.is_file():
            b = json.loads(budget.read_text(encoding="utf-8"))
            cost = float(b.get("cost_usd") or 0.0)
            turns = int(b.get("turns") or 0)
        start, end = tdir / "last-wake-start.timestamp", tdir / "last-wake.timestamp"
        if start.is_file() and end.is_file():
            s, e = _float(start.read_text().strip()), _float(end.read_text().strip())
            if s is not None and e is not None and e >= s:
                minutes = (e - s) / 60.0
    if tsv:
        if cost is None:
            cost = sum(_float(r.get("cost_usd")) or 0.0 for r in tsv)
        if turns is None:
            turns = sum(int(_float(r.get("num_turns")) or 0) for r in tsv)
        if minutes is None:
            minutes = sum(max(0.0, (_float(r.get("ended_at")) or 0) - (_float(r.get("started_at")) or 0))
                          for r in tsv) / 60.0
    model = model or next((r.get("model") for r in tsv if r.get("model")), "") or _transcript_model(run_dir)
    reflect_version = reflect_version or next(
        (r.get("reflect_version_tag") for r in tsv if r.get("reflect_version_tag")), "")
    if passed is None:
        check = run_dir / "pass-check-output.txt"
        if check.is_file():
            passed = PASS_MARK in check.read_text(encoding="utf-8", errors="replace")
    name = run_dir.name
    date = name[:10]
    rec = {
        "run_id": name, "item": item, "item_spec_id": item_spec_id or None,
        "model": model, "reflect_version": reflect_version,
        "reflect_commit": reflect_commit or next(
            (r.get("reflect_commit") for r in tsv if r.get("reflect_commit")), None),
        "passed": passed, "cost_usd": cost, "turns": turns, "minutes": minutes,
        "date": date, "source": "import", "notes": notes or None,
    }
    return validate(rec)


def import_run_dir(project_root: Path, run_dir: Path, **kw: Any) -> dict[str, Any]:
    """record_from_run_dir, then append it. Returns the written record."""
    return append_record(project_root, record_from_run_dir(run_dir, **kw))


def summarize(records: Iterable[dict[str, Any]]) -> str:
    """One line per record, for the CLI."""
    out = []
    for r in records:
        out.append(
            f"{r['date']}  {r['item']:<20} {'PASS' if r['passed'] else 'FAIL'}  "
            f"{r['model']:<20} v{r['reflect_version']:<9} ${r['cost_usd']:.2f}  "
            f"{r['turns']} turns  {r['minutes']:.1f} min  {r['run_id']}")
    return "\n".join(out)
