# <!-- @scry.entry
# id: code.benchmark-held-followup-attribution~75aa93a9
# kind: code
# status: active
# weight: 0.85
# tags:
#   - "scope:substrate"
#   - "substrate"
#   - "topic:benchmarks"
#   - "benchmarks"
#   - "topic:cost-attribution"
#   - "cost-attribution"
#   - "topic:deliverable"
#   - "deliverable"
#   - "topic:followup"
#   - "followup"
#   - "S-BMK5"
# summary: >
#   Benchmark cost attribution from held followups (rules A1 to A7 of
#   design.benchmark-lifecycle-loop~4ff27575 section 12). At wake end a
#   wake's cost, turns and wall-clock minutes are split equally over the
#   followups it held (open at the wake-start run point or at wake end,
#   or completed inside the wake); each followup's share goes to the
#   deliverable whose linked message it names, the rest is ambient. Each
#   deliverable gets an extras.wakes entry and recomputed actual_* sums;
#   every wake appends one "attribute" line to
#   tracks/<track>/state/benchmark-ledger.jsonl. Rule A8: the report
#   files the wake wrote (Write and Edit calls in its own transcript to
#   tracks/<track>/reports/*.md, and shell commands that write or rename
#   one, also when the path is spelled with shell variables) are
#   recorded as `reports` on each entry and on the ledger line. Each entry also names the model and the
#   reflect version the wake ran, and the deliverable gets actual_model
#   and actual_reflect_version: the one that carried the largest share
#   of the cost ("unknown" when no entry names one), with every value
#   named in actual_models and actual_reflect_versions. The estimation
#   engine matches analogs on actual_model. Rule A9 (unit M): a wake no
#   model answered (it received no assistant message, or only ones the
#   SDK made, model "<synthetic>") adds no entry and changes no row; its
#   ledger line has unanswered true, unanswered_reason, every share 0.0
#   and no rows. Rule A10: a first entry is not partial when every
#   earlier wake that held the message was unanswered (its line says so,
#   or a repair-unanswered line names it). Also: unanswered wake,
#   rate_limit wake gives no share, transcript_answered, with_wakes,
#   only_unanswered_before, repaired_wake_ids, actual_versions, which
#   model did the work, held followups, reports_from_transcript,
#   report link, Threads link, which report did a wake write,
#   wake cost to deliverable, actual_cost_usd, actual_turns,
#   actual_wall_clock_min, actual_wakes, actuals_partial, ambient share,
#   benchmark ledger, attribute event, unit B, compute_shares,
#   held_followups, attribute_wake_safely.
# rationale: >
#   The S-BMK4/S-BMK5 hooks attribute only to the task named in
#   state/active-task.yaml, which no wake writes, so no deliverable ever
#   had a cost. The followups a wake held are visible to the runtime
#   without the wake doing anything.
# applies: >
#   debugging why a deliverable has no actual_cost_usd, reading the
#   benchmark ledger, changing how wake cost is split, computing ambient
#   cost for a track, wiring attribution into wake end
# seeded_questions:
#   - "How is a wake's cost attributed to deliverables?"
#   - "Why does this deliverable have actuals_partial true?"
#   - "What is the ambient share in benchmark-ledger.jsonl?"
#   - "held followup attribution A1 A7"
#   - "benchmark-ledger.jsonl attribute event"
#   - "Why did a wake leave no entry on its deliverable?"
#   - "What does unanswered true mean on a benchmark ledger line?"
#   - "unanswered wake A9 A10 actuals_partial"
#   - "Where is a wake's report recorded on its deliverable?"
#   - "extras.wakes reports field"
# @scry.entry.end -->
"""Benchmark cost attribution from held followups (unit B).

Layers:

* Pure: ``compute_shares`` (A2, A4), ``apply_entry`` (A3, A5, A7),
  ``is_partial`` (A7). No files, no database.
* Files: ``snapshot_open`` (the wake-start view) and ``held_followups``
  (A1) read one instance's ``followup/`` directory.
* Writes: ``write_deliverable_entries`` (A3, L9: one records write lock,
  only attribution's own fields) and ``append_ledger_line``
  (A6, one line per wake id).
* Reports: ``reports_from_transcript`` (A8) reads one wake's own
  ``transcript.jsonl`` for the report files it wrote. The list goes on
  each ``extras.wakes`` entry and on the ledger line as ``reports``.
* Unanswered wakes (unit M): ``transcript_answered`` and
  ``message_from_model`` (A9), ``only_unanswered_before`` (A10), and
  ``with_wakes``, which computes every field derived from ``wakes`` for
  ``apply_entry`` and for the repair in ``unanswered_repair``.
* Run point: ``attribute_wake_safely`` is called once at wake end and
  never raises.

Attribution and the lifecycle reconciler do not call each other; the
one definition of "names" lives in ``agent.runtime.holders``.
"""
# @scry.bind attribution-impl~75aa93a9 design.benchmark-lifecycle-loop~4ff27575#Attribution, as sent
from __future__ import annotations

import fnmatch
import json
import os
import re
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from agent.runtime.benchmark import ledger_months
from agent.runtime.benchmark.records import Records
from agent.runtime.benchmark.record_ledger import (
    row_patch,
)
from agent.runtime.holders import (
    first_frontmatter,
    followup_names,
    normalize_ts,
    source_stem_from_head,
)

LEDGER_NAME = "benchmark-ledger.jsonl"
# A8: the tool calls that write a report, and where a track's reports live.
REPORT_TOOLS = ("Write", "Edit")
TRACKS_REL = ("agent", "runtime", "tracks")
OWN_FIELDS = (
    "wakes",
    "actual_cost_usd",
    "actual_turns",
    "actual_wall_clock_min",
    "actual_wakes",
    "actuals_partial",
    "actual_model",
    "actual_models",
    "actual_reflect_version",
    "actual_reflect_versions",
)
# The value of actual_model or actual_reflect_version when no wake entry
# names one. It matches no real model, so such a record is no analog.
UNKNOWN = "unknown"
# A9: the model name on an assistant message the SDK made itself (for
# example when the model API refused the request). No model wrote it.
SYNTHETIC_MODEL = "<synthetic>"
# The repair of unit M (agent.runtime.benchmark.unanswered_repair): the
# event of its row lines and the key that names the wakes it took out.
REPAIR_EVENT = "repair-unanswered"
REPAIR_WAKES_KEY = "unanswered_wake_ids"
# A10: a message's consumed_at may be this many seconds before the
# started_at of the wake whose BOOT consumed it (the two clocks are
# read a moment apart; the live record shows up to 1 second).
CONSUMED_SLACK_S = 5


@dataclass(frozen=True)
class HeldFollowup:
    """One followup file a wake held: its name and what it names."""

    name: str
    source_stem: str | None
    text: str = ""  # kept only when self-filed (source_stem is None)

    def names(self, stem: str) -> bool:
        return followup_names(self.source_stem, self.text, stem, self.name)


def iso(epoch: float) -> str:
    return datetime.fromtimestamp(epoch, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _stem(msg_path: str) -> str:
    return Path(str(msg_path)).stem


def linked_stems(extras: dict[str, Any]) -> list[str]:
    """Stems of a deliverable's linked messages, foreign links left out (A2)."""
    out = []
    for m in extras.get("inbox_messages") or []:
        if isinstance(m, dict) and m.get("msg_path") and not m.get("foreign"):
            out.append(_stem(m["msg_path"]))
    return out


# ------------------------------------------------------------------
# Pure
# ------------------------------------------------------------------


@dataclass
class Shares:
    """Result of compute_shares."""

    # Ledger "held" rows: one per (followup, deliverable or None).
    held: list[dict[str, Any]]
    # deliverable id -> total share of the wake.
    deliverables: dict[str, float]
    ambient: float


def compute_shares(
    held: list[HeldFollowup], deliverables: dict[str, dict[str, Any]]
) -> Shares:
    """A2 and A4: split one wake over the followups it held.

    ``deliverables`` maps id to extras for the deliverables owned by the
    wake's track. Each of k held followups gets 1/k; a followup naming
    linked messages of several deliverables splits its share equally;
    one naming none gives its share to ambient.
    """
    if not held:
        return Shares(held=[], deliverables={}, ambient=1.0)
    stems = {did: linked_stems(ex) for did, ex in deliverables.items()}
    k = len(held)
    rows: list[dict[str, Any]] = []
    per: dict[str, float] = {}
    ambient = 0.0
    for f in sorted(held, key=lambda h: h.name):
        share = 1.0 / k
        targets = sorted(did for did, ss in stems.items() if any(f.names(s) for s in ss))
        if not targets:
            ambient += share
            rows.append({"followup": f.name, "deliverable_id": None, "share": round(share, 6)})
            continue
        part = share / len(targets)
        for did in targets:
            per[did] = per.get(did, 0.0) + part
            rows.append({"followup": f.name, "deliverable_id": did, "share": round(part, 6)})
    return Shares(held=rows, deliverables=per, ambient=round(ambient, 6))


def make_entry(
    *,
    wake_id: str,
    instance: int,
    model: str | None,
    share: float,
    cost_usd: float | None,
    turns: int | None,
    wall_clock_min: float,
    ended_at: str,
    reports: list[str] | None = None,
    reflect_version: str | None = None,
) -> dict[str, Any]:
    """A3 entry: the wake's totals times this deliverable's share.

    ``reports`` (A8) is the whole list for the wake, not split by share:
    a list of paths, or None when it is not known. ``model`` and
    ``reflect_version`` are the model the wake ran on and the reflect
    version it ran (None when not known).
    """
    return {
        "wake_id": wake_id,
        "instance": int(instance),
        "model": model,
        "reflect_version": reflect_version,
        "share": round(share, 6),
        "cost_usd": None if cost_usd is None else round(float(cost_usd) * share, 6),
        "turns": round(float(turns or 0) * share, 2),
        "wall_clock_min": round(float(wall_clock_min) * share, 2),
        "ended_at": ended_at,
        "reports": None if reports is None else list(reports),
    }


def is_partial(
    extras: dict[str, Any], own_boot_stems: set[str], wake_started_at: str,
    only_unanswered: Any = None,
) -> bool:
    """A7: a linked message was consumed before this wake's own BOOT sweep.

    A message this wake's BOOT consumed is not partial. Any other linked
    (non-foreign) message with a consumed_at before the wake started was
    consumed by an earlier wake.

    A10: ``only_unanswered(stem, consumed_at)`` says whether every wake
    that held a followup naming that message, from its consumed_at to
    this wake's start, was unanswered. Such a message does not make the
    actuals partial: no work went uncounted. Without the callable, or
    when it raises, the answer is A7's.
    """
    for m in extras.get("inbox_messages") or []:
        if not (isinstance(m, dict) and m.get("msg_path")) or m.get("foreign"):
            continue
        if _stem(m["msg_path"]) in own_boot_stems:
            continue
        ts = normalize_ts(m.get("consumed_at"))
        if ts and ts < wake_started_at:
            if only_unanswered is not None:
                try:
                    if only_unanswered(_stem(m["msg_path"]), ts):
                        continue
                except Exception:  # noqa: BLE001
                    pass
            return True
    return False


def message_from_model(model: Any) -> bool:
    """A9: whether an assistant message naming this model came from a model.

    The SDK names the model of a message it made itself "<synthetic>".
    Any other value, a missing one included, counts as a model's.
    """
    return model != SYNTHETIC_MODEL


def transcript_answered(transcript_path: Path) -> bool | None:
    """Whether a wake's transcript holds an assistant message from a model.

    True when it holds one, False when it holds none (no assistant
    message at all, or only ones the SDK made). None when there is no
    transcript to read: the caller cannot tell.
    """
    try:
        fh = open(transcript_path, encoding="utf-8", errors="replace")
    except OSError:
        return None
    with fh:
        for raw in fh:
            if "AssistantMessage" not in raw:
                continue
            try:
                obj = json.loads(raw)
            except ValueError:
                continue
            if not isinstance(obj, dict) or obj.get("type") != "AssistantMessage":
                continue
            data = obj.get("data")
            if message_from_model(data.get("model") if isinstance(data, dict) else None):
                return True
    return False


def repaired_wake_ids(lines: list[dict[str, Any]]) -> set[str]:
    """A10.2: wake ids a repair line (unit M, M2) names as unanswered."""
    out: set[str] = set()
    for line in lines:
        if line.get("event") == REPAIR_EVENT:
            out.update(w for w in (line.get(REPAIR_WAKES_KEY) or []) if isinstance(w, str))
    return out


def _shift(ts: str, seconds: int) -> str:
    try:
        dt = datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        return ts
    return iso(dt.timestamp() + seconds)


def only_unanswered_before(
    lines: list[dict[str, Any]], *, deliverable_id: str, stem: str,
    consumed_at: str, wake_started_at: str, wake_id: str,
) -> bool:
    """A10.1 to A10.3, read from one track's ledger lines.

    The wakes looked at are the wake lines, other than this wake's, that
    started before this wake and ended at or after ``consumed_at``, and
    whose ``held`` list names the message: a BOOT followup of it (file
    name ``<time>-<stem>.md``) or a followup counted for this
    deliverable. True only when one of them is the wake that consumed
    the message (its window holds ``consumed_at``) and every one of them
    is unanswered: its line says so, or a repair line names its id.
    """
    repaired = repaired_wake_ids(lines)
    suffix = f"-{stem}.md"

    def names(row: Any) -> bool:
        if not isinstance(row, dict):
            return False
        name = str(row.get("followup") or "")
        return (name.endswith(suffix) or name == f"{stem}.md"
                or row.get("deliverable_id") == deliverable_id)

    held_by = [
        line for line in lines
        if line.get("event") == "attribute" and line.get("wake_id") != wake_id
        and any(names(r) for r in (line.get("held") or []))
        and str(line.get("started_at") or "") < wake_started_at
        and str(line.get("ended_at") or "") >= consumed_at
    ]
    limit = _shift(consumed_at, CONSUMED_SLACK_S)
    if not any(str(line.get("started_at") or "") <= limit for line in held_by):
        return False  # A10.3: the wake that consumed it left no line
    return all(
        line.get("unanswered") is True or line.get("wake_id") in repaired
        for line in held_by
    )


def _known(value: Any) -> str | None:
    """A model or version string a wake entry names, or None."""
    if isinstance(value, str) and value.strip() and value.strip() != UNKNOWN:
        return value.strip()
    return None


def _largest_share(wakes: list[dict[str, Any]], key: str) -> tuple[str, list[str]]:
    """The value of ``key`` that carried the most of the work, and all values.

    Each wake entry counts with its cost; when no entry that names a
    value has a cost, each counts with its turns, then as one wake. Two
    values with the same weight: the one whose latest wake is later.
    Returns (UNKNOWN, []) when no entry names a value.
    """
    named = [(w, _known(w.get(key))) for w in wakes]
    named = [(w, v) for w, v in named if v is not None]
    if not named:
        return UNKNOWN, []
    for weight_key in ("cost_usd", "turns", None):
        totals: dict[str, float] = {}
        for w, v in named:
            try:
                weight = 1.0 if weight_key is None else float(w.get(weight_key) or 0)
            except (TypeError, ValueError):
                weight = 0.0
            totals[v] = totals.get(v, 0.0) + weight
        if any(t > 0 for t in totals.values()):
            break
    latest: dict[str, str] = {}
    for w, v in named:
        latest[v] = max(latest.get(v, ""), str(w.get("wake_id") or ""))
    best = max(totals, key=lambda v: (totals[v], latest[v]))
    return best, sorted(totals)


def actual_versions(wakes: list[dict[str, Any]]) -> dict[str, Any]:
    """The model and reflect version that did a deliverable's work.

    Read from its wake entries. ``actual_model`` is the model that
    carried the largest share of the cost and ``actual_models`` every
    model named; the same for ``actual_reflect_version``. A value no
    entry names is ``"unknown"`` with an empty list: it is never taken
    from the planner's ``estimate_model`` stamp.
    """
    wakes = [w for w in wakes if isinstance(w, dict)]
    model, models = _largest_share(wakes, "model")
    version, versions = _largest_share(wakes, "reflect_version")
    return {
        "actual_model": model,
        "actual_models": models,
        "actual_reflect_version": version,
        "actual_reflect_versions": versions,
    }


def apply_entry(
    extras: dict[str, Any], entry: dict[str, Any], *, partial: bool
) -> dict[str, Any] | None:
    """A3, A5, A7: copy of extras with the entry added and sums recomputed.

    Returns None when an entry for the same wake id is already there.
    Only attribution's own fields change.
    """
    wakes = [w for w in (extras.get("wakes") or []) if isinstance(w, dict)]
    if any(w.get("wake_id") == entry["wake_id"] for w in wakes):
        return None
    first = not wakes
    out = with_wakes(extras, wakes + [dict(entry)])
    if first and partial:
        out["actuals_partial"] = True
    return out


# Every field with_wakes derives from the ``wakes`` list.
DERIVED_FIELDS = (
    "actual_cost_usd",
    "actual_turns",
    "actual_wall_clock_min",
    "actual_wakes",
    "actual_model",
    "actual_models",
    "actual_reflect_version",
    "actual_reflect_versions",
)


def with_wakes(extras: dict[str, Any], wakes: list[dict[str, Any]]) -> dict[str, Any]:
    """Copy of extras holding ``wakes`` and every field derived from it.

    The one place the sums are computed: apply_entry adds an entry with
    it and the unit M repair takes entries out with it. With no entry
    left, ``wakes`` and the derived fields are unset, as on a row that
    attribution never wrote (M3): a row with 0 cost and 0 minutes would
    be taken as an analog. ``actuals_partial`` is never touched here.
    """
    out = dict(extras)
    if not wakes:
        for key in ("wakes", *DERIVED_FIELDS):
            out.pop(key, None)
        return out
    out["wakes"] = list(wakes)
    costs = [w.get("cost_usd") for w in wakes]
    out["actual_cost_usd"] = (
        None if any(c is None for c in costs) else round(sum(float(c) for c in costs), 6)
    )
    out["actual_turns"] = round(sum(float(w.get("turns") or 0) for w in wakes), 2)
    out["actual_wall_clock_min"] = round(
        sum(float(w.get("wall_clock_min") or 0) for w in wakes), 2
    )
    out["actual_wakes"] = len(wakes)
    out.update(actual_versions(wakes))
    return out


# ------------------------------------------------------------------
# Files (A1)
# ------------------------------------------------------------------


def _read_held(p: Path) -> HeldFollowup | None:
    try:
        text = p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    src = source_stem_from_head(p.stem, text)
    return HeldFollowup(name=p.name, source_stem=src, text=text if src is None else "")


def _md(d: Path) -> list[Path]:
    try:
        return [p for p in d.iterdir() if p.suffix == ".md" and p.is_file()]
    except OSError:
        return []


def snapshot_open(followup_dir: Path) -> dict[str, HeldFollowup]:
    """Open followups of one instance (``followup/*.md``), keyed by file name.

    Taken at the wake-start run point and kept in the wake process, so a
    followup the wake later blocks, completes or deletes still counts.
    """
    out: dict[str, HeldFollowup] = {}
    for p in _md(followup_dir):
        h = _read_held(p)
        if h is not None:
            out[p.name] = h
    return out


def completed_inside(followup_dir: Path, started_at: str, ended_at: str) -> dict[str, HeldFollowup]:
    """Followups in ``.completed/`` whose close time is inside [start, end].

    Close time is the ``closed_at`` stamp, else the file mtime. A file
    whose mtime is before the start was closed before the wake (the
    stamp is written no later than the file), so it is not read.
    """
    out: dict[str, HeldFollowup] = {}
    for p in _md(followup_dir / ".completed"):
        try:
            mtime = iso(p.stat().st_mtime)
        except OSError:
            continue
        if mtime < started_at:
            continue
        h = _read_held(p)
        if h is None:
            continue
        try:
            head = p.read_text(encoding="utf-8", errors="replace")[:4096]
        except OSError:
            head = ""
        closed = normalize_ts(first_frontmatter(head).get("closed_at")) or mtime
        if started_at <= closed <= ended_at:
            out[p.name] = h
    return out


def held_followups(
    start: dict[str, HeldFollowup] | None,
    followup_dir: Path,
    started_at: str,
    ended_at: str,
) -> list[HeldFollowup]:
    """A1: open at the wake-start run point, open at wake end, or
    completed inside the wake. Blocked at both points is not held."""
    held: dict[str, HeldFollowup] = dict(start or {})
    for name, h in snapshot_open(followup_dir).items():
        held.setdefault(name, h)
    for name, h in completed_inside(followup_dir, started_at, ended_at).items():
        held.setdefault(name, h)
    return sorted(held.values(), key=lambda h: h.name)


# ------------------------------------------------------------------
# Reports the wake wrote (A8)
# ------------------------------------------------------------------


def _tool_file_paths(node: Any, out: list[str]) -> None:
    """Collect ``input.file_path`` of every Write or Edit call under node.

    A tool call in an SDK transcript is a block with ``name`` and
    ``input`` and no ``type`` field, so the match is on those two keys.
    """
    if isinstance(node, dict):
        if node.get("name") in REPORT_TOOLS and isinstance(node.get("input"), dict):
            fp = node["input"].get("file_path")
            if isinstance(fp, str) and fp:
                out.append(fp)
        for v in node.values():
            _tool_file_paths(v, out)
    elif isinstance(node, list):
        for v in node:
            _tool_file_paths(v, out)


def _bash_commands(node: Any, out: list[str]) -> None:
    """Collect ``input.command`` of every Bash call under node."""
    if isinstance(node, dict):
        if node.get("name") == "Bash" and isinstance(node.get("input"), dict):
            cmd = node["input"].get("command")
            if isinstance(cmd, str) and cmd:
                out.append(cmd)
        for v in node.values():
            _bash_commands(v, out)
    elif isinstance(node, list):
        for v in node:
            _bash_commands(v, out)


_HEREDOC = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")
_REDIRECT = re.compile(r"(?:>>|>\||>|\btee(?:\s+-a)?\s)\s*(['\"]?)([^\s'\";&|()<>]+)\1")
_ASSIGN_ANY = re.compile(
    r"(?:^|[\s;&|(])([A-Za-z_][A-Za-z0-9_]*)=(?:['\"]?(\$\(|`)|(['\"]?)([^\s'\";&|()<>]*)\3)"
)
_VAR_USE = re.compile(r"\$(?:\{([A-Za-z_][A-Za-z0-9_]*)\}|([A-Za-z_][A-Za-z0-9_]*))")
# The part of a path that the command does not spell (see _expand_vars).
UNSPELLED = "*"
# A name with an unspelled part must spell at least this many characters.
UNSPELLED_MIN_SPELLED = 12
_SEGMENT = re.compile(r"&&|\|\||[;|\n]")
_REPORT_NAME = re.compile(r"^\d{4}-\d{2}-\d{2}T")


def _strip_heredocs(cmd: str) -> str:
    """The command without its heredoc bodies.

    A body is the report's own text. A line of it such as
    ``> see reports/x.md`` is a quotation, not a redirect.
    """
    out: list[str] = []
    end: str | None = None
    for line in cmd.split("\n"):
        if end is not None:
            if line.strip() == end:
                end = None
            continue
        out.append(line)
        m = _HEREDOC.search(line)
        if m:
            end = m.group(2)
    return "\n".join(out)


def _expand_vars(word: str, cmd: str, end: int) -> str:
    """``word`` with each ``$NAME`` or ``${NAME}`` replaced by its value.

    The value is the one the command assigned last before position
    ``end``; a shell call starts with no variables of the wake's own, so
    only the same command is read. A variable whose value is the result
    of a command (``NOW=$(date ...)``), or that the command never set,
    becomes ``UNSPELLED``: the transcript does not hold that text.
    """
    if "$" not in word:
        return word
    values: dict[str, str] = {}

    def value_of(m: re.Match) -> str:
        return values.get(m.group(1) or m.group(2), UNSPELLED)

    for a in _ASSIGN_ANY.finditer(cmd, 0, end):
        values[a.group(1)] = (
            UNSPELLED if a.group(2) else _VAR_USE.sub(value_of, a.group(4))
        )
    return _VAR_USE.sub(value_of, word)


def _bash_written_paths(cmd: str) -> list[str]:
    """The paths a shell command writes, as the command spells them.

    Three forms count: the target of a redirect (``>``, ``>>``, ``>|``)
    or of ``tee``; the destination of ``mv``, ``git mv`` or ``cp``; and
    either of those spelled with variables the same command assigned
    before it (``r=path; cat > "$r"``, ``R=dir; mv a "$R/b.md"``). A
    part that comes from a command (``$(date ...)``) is returned as
    ``UNSPELLED``. A path the command only reads (``cat``, ``sed``,
    ``git add``) does not count.
    """
    cmd = _strip_heredocs(cmd)
    out: list[str] = []
    for m in _REDIRECT.finditer(cmd):
        target = _expand_vars(m.group(2), cmd, m.start())
        if target:
            out.append(target)
    start = 0
    bounds = [(m.start(), m.end()) for m in _SEGMENT.finditer(cmd)] + [(len(cmd), len(cmd))]
    for seg_end, next_start in bounds:
        seg, seg_start = cmd[start:seg_end], start
        start = next_start
        words = seg.split()
        if words[:2] == ["git", "mv"]:
            words = words[2:]
        elif words[:1] in (["mv"], ["cp"]):
            words = words[1:]
        else:
            continue
        args = [w.strip("'\"") for w in words if not w.startswith("-")]
        # A trailing redirect (2>/dev/null) is not the destination.
        args = [w for w in args if ">" not in w and "<" not in w]
        if len(args) >= 2:
            out.append(_expand_vars(args[-1], cmd, seg_start))
    return out


def _one_report_that_fits(pattern: str, reports_dir: str) -> str | None:
    """The one file in the reports folder a name with an unspelled part fits."""
    spelled = pattern.replace(UNSPELLED, "")
    if len(spelled) - len(".md") < UNSPELLED_MIN_SPELLED:
        return None
    try:
        names = [n for n in os.listdir(reports_dir) if fnmatch.fnmatchcase(n, pattern)]
    except OSError:
        return None
    return names[0] if len(names) == 1 else None


def _bash_report(spelled: str, track: str, root: Path, reports_dir: str) -> str | None:
    """The report file a shell path names, or None.

    A shell path is relative to a directory the transcript does not
    record, so it is matched by its spelling: an absolute path, a path
    from the project root, a path ending in ``reports/<name>``, or a
    bare file name that starts with a timestamp. Another track's
    reports folder is refused by name.

    A file name with an unspelled part (``UNSPELLED``, from a variable
    that holds a command's result) names the one file in this track's
    reports folder that fits it. With two files that fit, or with fewer
    than ``UNSPELLED_MIN_SPELLED`` characters spelled, it names none. A
    folder with an unspelled part names none.
    """
    if not spelled.endswith(".md"):
        return None
    norm = spelled.replace("\\", "/")
    folder, name = os.path.dirname(norm), os.path.basename(norm)
    if UNSPELLED in folder:
        return None
    if UNSPELLED in name:
        if "?" in name or "[" in name:
            return None
        fitted = _one_report_that_fits(name, reports_dir)
        if fitted is None:
            return None
        name = fitted
        spelled = norm = f"{folder}/{name}" if folder else name
    full = os.path.join(reports_dir, name)
    p = Path(spelled)
    if p.is_absolute():
        return full if os.path.realpath(p) == full else None
    own = "/".join(TRACKS_REL) + f"/{track}/reports/{name}"
    if "tracks/" in norm:
        return full if norm == own or norm.endswith("/" + own) else None
    parent = os.path.basename(folder)
    if parent == "reports" or (parent == "" and _REPORT_NAME.match(name)):
        return full
    return None


def reports_from_transcript(
    transcript_path: Path | None, track: str, root: Path
) -> list[str] | None:
    """A8: the report files a wake wrote, read from its own transcript.

    Returns the paths, relative to ``root``, of the ``.md`` files directly
    in ``agent/runtime/tracks/<track>/reports/`` that the wake wrote, in
    the order they were first written, each once. Two kinds of call
    count. A Write or Edit call counts by its ``file_path``; a relative
    one is read against ``root``, the wake's working directory. A Bash
    call counts when its command writes the file: a redirect or ``tee``
    to it, or ``mv``, ``git mv`` or ``cp`` with it as the destination
    (see ``_bash_written_paths`` and ``_bash_report``). A path is kept
    only if the file exists, so a refused Write leaves no dead link and
    a report that was renamed is linked under its new name.

    Not seen: a report that a script writes (``open(path, "w")``).

    Returns ``[]`` when the wake wrote no report and ``None`` when the
    transcript is missing or cannot be read (not known). Reports that
    other instances wrote are never returned: only this transcript's own
    calls count, not the files in the directory.
    """
    if transcript_path is None:
        return None
    root = Path(root)
    rel_dir = Path(*TRACKS_REL) / track / "reports"
    reports_dir = os.path.realpath(root / rel_dir)
    out: list[str] = []
    seen: set[str] = set()
    try:
        fh = open(transcript_path, encoding="utf-8", errors="replace")
    except OSError:
        return None
    try:
        with fh:
            for line in fh:
                if ".md" not in line:
                    continue
                try:
                    obj = json.loads(line)
                except ValueError:
                    continue
                fulls: list[str] = []
                paths: list[str] = []
                _tool_file_paths(obj, paths)
                for fp in paths:
                    p = Path(fp)
                    fulls.append(os.path.realpath(p if p.is_absolute() else root / p))
                commands: list[str] = []
                _bash_commands(obj, commands)
                for cmd in commands:
                    for spelled in _bash_written_paths(cmd):
                        named = _bash_report(spelled, track, root, reports_dir)
                        if named:
                            fulls.append(named)
                for full in fulls:
                    if not full.endswith(".md") or os.path.dirname(full) != reports_dir:
                        continue
                    if full in seen or not os.path.isfile(full):
                        continue
                    seen.add(full)
                    out.append((rel_dir / os.path.basename(full)).as_posix())
    except OSError:
        return None
    return out


# ------------------------------------------------------------------
# Writes (A3 with L9, A6)
# ------------------------------------------------------------------


def load_track_deliverables(
    db_path: Path, track: str, tracks_root: Path | None = None,
) -> dict[str, dict[str, Any]]:
    """Deliverables owned by a track that have at least one linked message,
    from the ledgers under ``tracks_root`` (default: the database's)."""
    if not db_path.exists():
        return {}
    records = Records.for_db(db_path) if tracks_root is None else Records.at(tracks_root)
    rows = records.deliverables(where=lambda ex: ex.get("owning_track") == track)
    return {r["id"]: r["extras"] for r in rows if linked_stems(r["extras"])}


def write_deliverable_entries(
    db_path: Path,
    entries: dict[str, dict[str, Any]],
    *,
    own_boot_stems: set[str],
    wake_started_at: str,
    ledger_path: Path | None = None,
    ledger_line: dict[str, Any] | None = None,
) -> int:
    """L9: read and write each row under one records write lock,
    changing only attribution's own fields. Returns rows written.

    Unit C: the ledger comes before the rows. With ``ledger_line`` (the
    wake's attribute line) and ``ledger_path``, the line is appended
    with ``rows``: the patch made to each deliverable row, by row id.
    When the wake id already has a line, or no line is passed, each row
    change gets a row line of its own (event ``attribute-row``).
    """
    if not entries or not db_path.exists():
        return 0
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    # A10: the track's ledger lines, read once and only when a row's
    # first entry would be marked partial.
    history: list[list[dict[str, Any]]] = []

    def only_unanswered(did: str, wake_id: str):
        def check(stem: str, consumed_at: str) -> bool:
            if ledger_path is None:
                return False
            if not history:
                history.append(ledger_months.history(ledger_path))
            return only_unanswered_before(
                history[0], deliverable_id=did, stem=stem, consumed_at=consumed_at,
                wake_started_at=wake_started_at, wake_id=wake_id,
            )
        return check

    records = (Records.for_db(db_path) if ledger_path is None
               else Records.at(ledger_path.parents[2]))
    with records.write() as w:
        changes: list[tuple[str, dict[str, Any], dict[str, Any]]] = []
        for did, entry in sorted(entries.items()):
            current = records.extras(did)
            if current is None:
                continue
            # is_partial is asked only for a first entry: A10 reads the
            # ledger, and partial is set on no other entry.
            first = not [x for x in (current.get("wakes") or []) if isinstance(x, dict)]
            new = apply_entry(
                current, entry,
                partial=first and is_partial(
                    current, own_boot_stems, wake_started_at,
                    only_unanswered(did, str(entry.get("wake_id") or "")),
                ),
            )
            if new is not None:
                changes.append((did, current, new))
        in_wake_line = False
        if changes and ledger_line is not None and ledger_path is not None:
            rows = {
                did: {"kind": "deliverable", **(row_patch(current, new, now) or {})}
                for did, current, new in changes
            }
            for did in rows:
                w.carry(did, str(ledger_line.get("track") or "") or None)
            in_wake_line = append_ledger_line(ledger_path, {**ledger_line, "rows": rows})
        for did, _current, new in changes:
            if not in_wake_line:     # the wake line already holds the patch
                w.update(did, new, "attribute-row", "attribution")
    return len(changes)


def _has_wake_line(fh, wake_id: str) -> bool:
    """Whether an open ledger already holds the attribute line of a wake."""
    key = json.dumps(wake_id)
    fh.seek(0)
    for existing in fh:
        if key not in existing or '"attribute"' not in existing:
            continue
        try:
            obj = json.loads(existing)
        except ValueError:
            continue
        if (isinstance(obj, dict) and obj.get("event") == "attribute"
                and obj.get("wake_id") == wake_id):
            return True
    return False


def append_ledger_line(ledger_path: Path, line: dict[str, Any]) -> bool:
    """A6: append one line unless the wake id already has one.

    The check and the append happen under an exclusive flock on the
    ledger, and the line is written with one write call, so several
    instances of a track can share the file. Returns True if written.
    The check reads each candidate line as JSON: a wake id that only
    appears inside another line (a row patch that names it) is no match.
    """
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(line) + "\n"
    with ledger_months.locked(ledger_path, "a+", encoding="utf-8") as fh:
        if _has_wake_line(fh, line["wake_id"]):
            return False
        fh.seek(0, 2)
        fh.write(data)
        fh.flush()
    return True


# ------------------------------------------------------------------
# Run point: wake end
# ------------------------------------------------------------------


def _log(msg: str) -> None:
    try:
        print(f"[bmk5-attribution] {msg}", file=sys.stderr)
    except Exception:  # noqa: BLE001
        pass


def attribute_wake(
    *,
    track: str,
    instance: int,
    wake_id: str,
    model: str | None,
    cost_usd: float | None,
    turns: int | None,
    started_epoch: float,
    ended_epoch: float,
    reflect_commit: str | None,
    start_snapshot: dict[str, HeldFollowup] | None,
    own_boot_stems: set[str] | None,
    instance_dir: Path,
    track_dir: Path,
    db_path: Path,
    transcript_path: Path | None = None,
    project_root: Path | None = None,
    reflect_version: str | None = None,
    answered: bool | None = None,
    unanswered_reason: str | None = None,
) -> dict[str, Any]:
    """Attribute one ended wake. Returns the ledger line.

    The deliverable writes and the ledger line are independent: a failure
    in one is logged and does not skip the other. ``transcript_path`` and
    ``project_root`` are for A8; without both, ``reports`` is null.

    A9: ``answered`` is False when no response from a model reached the
    wake (it received no assistant message, or only ones the SDK made).
    Such a wake adds no entry and changes no row; its line has
    ``unanswered`` true, ``unanswered_reason`` (the error name the SDK
    gave, or null), every share 0.0 and no ``rows``. True or None (the
    caller cannot tell) is attributed as an answered wake, and the line
    has no new key.
    """
    unanswered = answered is False
    started_at, ended_at = iso(started_epoch), iso(ended_epoch)
    wall = max(0.0, (float(ended_epoch) - float(started_epoch)) / 60.0)
    boot = {Path(s).stem if s.endswith(".md") else s for s in (own_boot_stems or set())}
    error = None
    try:
        held = held_followups(start_snapshot, instance_dir / "followup", started_at, ended_at)
    except Exception as exc:  # noqa: BLE001
        _log(f"{track} n{instance} {wake_id}: held followups unreadable: "
             f"{type(exc).__name__}: {exc}")
        held, error = [], "held-unreadable"
    reports: list[str] | None = None
    try:
        if transcript_path is not None and project_root is not None:
            reports = reports_from_transcript(Path(transcript_path), track, Path(project_root))
    except Exception as exc:  # noqa: BLE001
        _log(f"{track} n{instance} {wake_id}: reports unreadable: "
             f"{type(exc).__name__}: {exc}")
        reports = None
    shares = Shares(held=[], deliverables={}, ambient=1.0)
    entries: dict[str, dict[str, Any]] = {}
    try:
        delivs = (load_track_deliverables(db_path, track, track_dir.parent)
                  if held else {})
        shares = compute_shares(held, delivs)
        entries = {
            did: make_entry(
                wake_id=wake_id, instance=instance, model=model, share=share,
                cost_usd=cost_usd, turns=turns, wall_clock_min=wall, ended_at=ended_at,
                reports=reports, reflect_version=reflect_version,
            )
            for did, share in shares.deliverables.items()
        }
    except Exception as exc:  # noqa: BLE001
        _log(f"{track} n{instance} {wake_id}: shares not computed: "
             f"{type(exc).__name__}: {exc}")
        error, entries = "deliverable-write-failed", {}
        if held:
            # Shares were never computed: record the held files as ambient.
            k = len(held)
            shares = Shares(
                held=[{"followup": h.name, "deliverable_id": None,
                       "share": round(1.0 / k, 6)} for h in held],
                deliverables={}, ambient=1.0,
            )
    if unanswered:
        # A9.4 and A9.5: no entry, and the held list keeps each followup
        # and the deliverable it names with share 0.0.
        entries = {}
        shares = Shares(
            held=[{**row, "share": 0.0} for row in shares.held],
            deliverables={}, ambient=0.0,
        )
    line = {
        "event": "attribute",
        "wake_id": wake_id,
        "track": track,
        "instance": int(instance),
        "started_at": started_at,
        "ended_at": ended_at,
        "model": model,
        "reflect_commit": reflect_commit,
        "reflect_version": reflect_version,
        "cost_usd": None if cost_usd is None else round(float(cost_usd), 6),
        "turns": turns,
        "wall_clock_min": round(wall, 2),
        "held": shares.held,
        "ambient_share": shares.ambient,
        "reports": reports,
    }
    if error:
        line["error"] = error
    if unanswered:
        line["unanswered"] = True
        line["unanswered_reason"] = (
            unanswered_reason if isinstance(unanswered_reason, str) and unanswered_reason
            else None
        )
    ledger_path = track_dir / "state" / LEDGER_NAME
    # Unit C: the line is appended inside the row transaction, before
    # the rows, and carries the patch made to each row.
    try:
        write_deliverable_entries(
            db_path, entries, own_boot_stems=boot, wake_started_at=started_at,
            ledger_path=ledger_path, ledger_line=line,
        )
    except Exception as exc:  # noqa: BLE001
        _log(f"{track} n{instance} {wake_id}: deliverable write failed: "
             f"{type(exc).__name__}: {exc}")
        line["error"] = "deliverable-write-failed"
    # A wake that changed no row, or whose row write failed before the
    # line went out, still gets its line. A second append is a no-op.
    try:
        append_ledger_line(ledger_path, line)
    except Exception as exc:  # noqa: BLE001
        _log(f"{track} n{instance} {wake_id}: ledger append failed: "
             f"{type(exc).__name__}: {exc}")
    return line


def attribute_wake_safely(**kw: Any) -> dict[str, Any] | None:
    """attribute_wake for the wake-end run point: never raises."""
    try:
        return attribute_wake(**kw)
    except Exception as exc:  # noqa: BLE001
        _log(f"{kw.get('track')} {kw.get('wake_id')}: {type(exc).__name__}: {exc}")
        return None


def snapshot_safely(followup_dir: Path) -> dict[str, HeldFollowup] | None:
    """snapshot_open for the wake-start run point: never raises."""
    try:
        return snapshot_open(followup_dir)
    except Exception as exc:  # noqa: BLE001
        _log(f"snapshot {followup_dir}: {type(exc).__name__}: {exc}")
        return None
