# @scry.bind impl~82043310 spec.deliverable~5af0b171#FR3
"""Module I — CLI surface for the deliverable primitive.

<!-- @scry.entry
id: code.deliverable-i-cli~3a2c91d4
kind: code
status: active
weight: 0.7
tags:
  - "scope:substrate"
  - "substrate"
  - "topic:deliverable"
  - "deliverable"
  - "topic:cli"
  - "cli"
  - "module-i"
summary: >
  Module I of the deliverable-primitive implementation. The CLI
  surface that maps user operations to A/B/G calls: open (mint +
  draft marker), close (G.close_scoped flow), cite (write M2
  frontmatter into a wake report or M1 active-deliverable.yaml),
  list (scan agent/deliverables/ and filter). Argparse-based main()
  is the substrate entry point; Python callers can drive the
  pure functions directly. Also: deliverable CLI module, FR3 trigger
  CLI, reflect deliverable open close cite list, M1 active
  deliverable yaml writer, M2 wake report frontmatter upsert.
rationale: >
  Without module I, the deliverable primitive has no operator
  surface — A/B/G are libraries with no callers. The CLI is the
  FR3-trigger actor.
applies: opening a scoped deliverable from the substrate, closing a deliverable with drift_reason, citing a deliverable from a wake report, listing deliverables for an operator
seeded_questions:
  - "How does main open a deliverable from the CLI?"
  - "How is M1 active-deliverable.yaml written?"
  - "How is M2 cited in a wake report?"
  - "deliverable CLI module"
  - "i_cli open close cite list"
@scry.entry.end -->

Implements:

  FR3   — Lifecycle-transition triggers (CLI is the actor).
  Operates A/B/G surfaces only — no new lifecycle logic.

Public surface (Python callers):

  open_scoped     — mint id, build draft marker, save.
  close_scoped_cli — load + close via G.close_scoped.
  cite_in_report  — upsert `deliverable:` in report frontmatter.
  set_m1          — write `<track>/state/active-deliverable.yaml`.
  list_deliverables — scan + filter agent/deliverables/.
  main(argv)      — argparse driver.

Decisions reserved for main, now made here (per directive):

  * **Mint callable injection.** `open_scoped` takes
    `id_minter: Callable[[str], str]`. Production wires it to
    `scry_mint_with_check` (caller's responsibility); tests inject
    a deterministic fixture. INV-5 is then enforced because
    save_marker requires minted=True.
  * **Promotion signal.** I does NOT auto-activate. Activation is
    E's job (auto-promote on first attribution per FR3). I creates
    drafts; callers wait for the wake-end hook to flip lifecycle.
  * **List output is JSON.** main prints structured JSON on
    stdout — operator-friendly + agent-friendly.
  * **M1 + M2 separated.** `set_m1` and `cite_in_report` are
    distinct entry points; an operator may use either, the wake-end
    hook reads both via module E.

This module never imports module E, J, or the runtime hook. The
dependency graph stays acyclic (I → A, B, G; B → A; G → A, B, F, H).
"""

from __future__ import annotations

import argparse
import json
import sys
import yaml
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Iterable, Optional

from agent.runtime.deliverable import a_marker
from agent.runtime.deliverable.a_marker import (
    DeliverableMarker,
    MarkerValidationError,
    load_marker,
    save_marker,
    validate_id,
)
from agent.runtime.deliverable.g_closeout import (
    CloseOutcome,
    close_scoped,
)
from agent.runtime.deliverable.f_actuals import Ledger
from agent.runtime.deliverable.h_publisher import CorpusPublisher


# ------------------------------------------------------------------
# Errors
# ------------------------------------------------------------------


class CLIError(Exception):
    """Raised on operator-facing errors (bad args, missing file)."""


# ------------------------------------------------------------------
# Constants
# ------------------------------------------------------------------


_M1_FILENAME = "active-deliverable.yaml"
_M1_DELIVERABLE_KEY = "deliverable"
_M1_SET_AT_KEY = "set_at"
_FRONTMATTER_DELIM = "---"


# ------------------------------------------------------------------
# IdMinter Protocol — mints scry IDs
# ------------------------------------------------------------------


IdMinter = Callable[[str], str]
"""Slug-prefix → full deliverable id (e.g. 'impl-foo' →
'deliverable.impl-foo~abc12345'). Production: scry_mint_with_check.
Tests: deterministic fixture."""


# ------------------------------------------------------------------
# `open` — mint and write a draft scoped deliverable
# ------------------------------------------------------------------


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _coerce_iso_utc(dt: Optional[datetime]) -> str:
    if dt is None:
        return _utc_now_iso()
    if dt.tzinfo is None:
        raise CLIError(
            f"opened_at must be timezone-aware UTC, got naive {dt!r}"
        )
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def open_scoped(
    slug: str,
    *,
    summary: str,
    rationale: str,
    applies: str,
    seeded_questions: list[str],
    tags: list[str],
    track: str,
    estimate_cost_usd: float,
    estimate_wakes: int,
    estimate_wall_clock_hours: float,
    estimate_wake_time_hours: float,
    id_minter: IdMinter,
    opened_at: Optional[datetime] = None,
    weight: float = 0.5,
    extra_other: Optional[dict[str, Any]] = None,
) -> DeliverableMarker:
    """Mint a scoped deliverable id and write a draft marker.

    INV-5 is enforced: ``id_minter`` is invoked here and the result
    is passed to save_marker with ``minted=True``. A bad-shape return
    from ``id_minter`` is caught by ``validate_id`` before save.

    Returns the persisted DeliverableMarker.
    """
    if not slug or not slug.replace("-", "").isalnum():
        raise CLIError(
            f"slug must be [a-z0-9-]+, got {slug!r}"
        )
    deliverable_id = id_minter(slug)
    validate_id(deliverable_id, "scoped")

    extras: dict[str, Any] = {
        "shape": "scoped",
        "track": track,
        "lifecycle": "draft",
        "opened_at": _coerce_iso_utc(opened_at),
        "estimate_cost_usd": float(estimate_cost_usd),
        "estimate_wakes": int(estimate_wakes),
        "estimate_wall_clock_hours": float(estimate_wall_clock_hours),
        "estimate_wake_time_hours": float(estimate_wake_time_hours),
    }

    marker = DeliverableMarker(
        id=deliverable_id,
        summary=summary,
        status="draft",
        weight=weight,
        tags=list(tags),
        rationale=rationale,
        applies=applies,
        seeded_questions=list(seeded_questions),
        extras=extras,
        other=dict(extra_other or {}),
    )
    save_marker(marker, minted=True)
    return marker


# ------------------------------------------------------------------
# `close` — load + G.close_scoped
# ------------------------------------------------------------------


def close_scoped_cli(
    deliverable_id: str,
    *,
    ledger: Ledger,
    closed_at: Optional[datetime] = None,
    drift_reason: Optional[str] = None,
    publisher: Optional[CorpusPublisher] = None,
    model: str = "claude-opus-4-7",
    publish: bool = True,
    persist: bool = True,
) -> CloseOutcome:
    """CLI wrapper around G.close_scoped.

    Loads the marker by id, then delegates to close_scoped. Returns
    the full CloseOutcome (marker, actuals, drift summary, publish
    outcome). FR3 enforcement (draft must activate before close) is
    G's responsibility.
    """
    closed_at = closed_at if closed_at is not None else datetime.now(timezone.utc)
    if closed_at.tzinfo is None:
        raise CLIError(
            f"closed_at must be timezone-aware UTC, got naive {closed_at!r}"
        )
    marker = load_marker(deliverable_id)
    return close_scoped(
        marker,
        closed_at=closed_at.astimezone(timezone.utc),
        ledger=ledger,
        model=model,
        publisher=publisher,
        drift_reason=drift_reason,
        publish=publish,
        persist=persist,
    )


# ------------------------------------------------------------------
# `cite` — write M2 into a wake report's frontmatter
# ------------------------------------------------------------------


def cite_in_report(
    deliverable_id: str,
    *,
    report_path: Path,
) -> Path:
    """Upsert ``deliverable: <id>`` in the report's YAML frontmatter.

    Creates the frontmatter block if absent; otherwise updates the
    `deliverable:` key in-place. Other frontmatter keys are
    preserved. Returns the report path.

    This is the M2 surface — module E's ``read_m2_from_report``
    reads the very key written here.
    """
    if not report_path.exists():
        raise CLIError(f"report not found: {report_path}")
    text = report_path.read_text(encoding="utf-8")
    new_text = _upsert_frontmatter_key(
        text,
        key=_M1_DELIVERABLE_KEY,
        value=deliverable_id,
    )
    report_path.write_text(new_text, encoding="utf-8")
    return report_path


def _upsert_frontmatter_key(text: str, *, key: str, value: str) -> str:
    """Upsert a top-level key into a Jekyll-style YAML frontmatter.

    If the file has no leading frontmatter block, prepend one with
    just {key: value}. If it has a block, parse the YAML, set the
    key, and re-serialize. The scry-marker comment is NOT treated as
    frontmatter.
    """
    lines = text.splitlines(keepends=False)
    # Find leading blank lines.
    i = 0
    while i < len(lines) and lines[i].strip() == "":
        i += 1
    leading_blank = "\n".join(lines[:i]) + ("\n" if i > 0 else "")

    has_frontmatter = (
        i < len(lines) and lines[i].strip() == _FRONTMATTER_DELIM
    )

    if not has_frontmatter:
        # Prepend a fresh frontmatter block.
        block = f"{_FRONTMATTER_DELIM}\n{key}: {value}\n{_FRONTMATTER_DELIM}\n\n"
        return block + text

    # Find closing delimiter.
    open_idx = i
    j = i + 1
    while j < len(lines):
        if lines[j].strip() == _FRONTMATTER_DELIM:
            break
        j += 1
    if j >= len(lines):
        raise CLIError(
            "frontmatter block unterminated (no closing '---')"
        )
    inner = "\n".join(lines[open_idx + 1:j])
    data: dict[str, Any] = {}
    if inner.strip():
        parsed = yaml.safe_load(inner)
        if parsed is None:
            data = {}
        elif isinstance(parsed, dict):
            data = parsed
        else:
            raise CLIError(
                f"frontmatter is not a YAML mapping (got {type(parsed).__name__})"
            )
    data[key] = value
    new_inner = yaml.safe_dump(data, sort_keys=False).rstrip()
    new_block = (
        f"{_FRONTMATTER_DELIM}\n{new_inner}\n{_FRONTMATTER_DELIM}"
    )
    tail = "\n".join(lines[j + 1:])
    if tail and not tail.startswith("\n"):
        tail = "\n" + tail
    rebuilt = leading_blank + new_block + tail
    # Preserve trailing newline if original had one.
    if text.endswith("\n") and not rebuilt.endswith("\n"):
        rebuilt += "\n"
    return rebuilt


# ------------------------------------------------------------------
# `set-m1` — write a track's active-deliverable.yaml
# ------------------------------------------------------------------


def set_m1(
    deliverable_id: str,
    *,
    track_state_dir: Path,
    set_at: Optional[datetime] = None,
) -> Path:
    """Write or overwrite ``<track>/state/active-deliverable.yaml``.

    This is the M1 surface — module E's ``read_active_deliverable``
    reads the key written here.
    """
    if set_at is None:
        set_at = datetime.now(timezone.utc)
    if set_at.tzinfo is None:
        raise CLIError(
            f"set_at must be timezone-aware UTC, got naive {set_at!r}"
        )
    track_state_dir.mkdir(parents=True, exist_ok=True)
    path = track_state_dir / _M1_FILENAME
    payload = {
        _M1_DELIVERABLE_KEY: deliverable_id,
        _M1_SET_AT_KEY: set_at.astimezone(timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        ),
    }
    path.write_text(
        yaml.safe_dump(payload, sort_keys=False),
        encoding="utf-8",
    )
    return path


def clear_m1(track_state_dir: Path) -> bool:
    """Remove ``<track>/state/active-deliverable.yaml`` if present.

    Returns True if a file was removed, False if it was already absent.
    """
    path = track_state_dir / _M1_FILENAME
    if path.exists():
        path.unlink()
        return True
    return False


# ------------------------------------------------------------------
# `list` — scan agent/deliverables/ with filters
# ------------------------------------------------------------------


@dataclass
class DeliverableSummary:
    """Compact projection of a marker for list output."""

    id: str
    track: str
    shape: str
    lifecycle: str
    status: str
    opened_at: str
    closed_at: Optional[str]
    summary: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "track": self.track,
            "shape": self.shape,
            "lifecycle": self.lifecycle,
            "status": self.status,
            "opened_at": self.opened_at,
            "closed_at": self.closed_at,
            "summary": self.summary,
        }


def _iso_str(v: Any) -> str:
    """Coerce a YAML-parsed datetime back to its ISO 8601 UTC string.

    YAML's safe_load turns an ISO timestamp like '2026-05-20T09:35:00Z'
    into a Python datetime. The deliverable display surface needs the
    original string shape regardless of which side of the parse the
    value entered from. Naive datetimes are assumed UTC (the file is
    canonical UTC per FR1's opened_at definition).
    """
    if isinstance(v, datetime):
        if v.tzinfo is None:
            v = v.replace(tzinfo=timezone.utc)
        return v.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return str(v) if v is not None else ""


def _summarize(marker: DeliverableMarker) -> DeliverableSummary:
    extras = marker.extras
    return DeliverableSummary(
        id=marker.id,
        track=str(extras.get("track", "")),
        shape=str(extras.get("shape", "")),
        lifecycle=str(extras.get("lifecycle", "")),
        status=marker.status,
        opened_at=_iso_str(extras.get("opened_at", "")),
        closed_at=(
            _iso_str(extras["closed_at"]) if "closed_at" in extras else None
        ),
        summary=marker.summary.strip(),
    )


def list_deliverables(
    *,
    track: Optional[str] = None,
    status: Optional[str] = None,
    shape: Optional[str] = None,
    deliverables_dir: Optional[Path] = None,
) -> list[DeliverableSummary]:
    """Scan the deliverables dir and return filtered summaries.

    Sort order: opened_at descending (newest first), then id.
    Markers that fail to parse are silently skipped (operator
    visibility is the CLI's responsibility, not the library's).
    """
    base = (
        deliverables_dir
        if deliverables_dir is not None
        else a_marker.DELIVERABLES_DIR
    )
    if not base.exists():
        return []
    summaries: list[DeliverableSummary] = []
    for path in sorted(base.glob("deliverable.*.md")):
        # Derive id from filename (strip .md).
        deliverable_id = path.stem
        try:
            marker = load_marker(deliverable_id)
        except (FileNotFoundError, MarkerValidationError):
            continue
        if track is not None and marker.extras.get("track") != track:
            continue
        if status is not None and marker.status != status:
            continue
        if shape is not None and marker.extras.get("shape") != shape:
            continue
        summaries.append(_summarize(marker))
    summaries.sort(key=lambda s: (s.opened_at, s.id), reverse=True)
    return summaries


# ------------------------------------------------------------------
# argparse driver
# ------------------------------------------------------------------


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="reflect deliverable",
        description=(
            "Operate on deliverable markers (FR3 triggers). Module I "
            "of the deliverable primitive."
        ),
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    # open
    p_open = sub.add_parser("open", help="open a scoped deliverable (draft)")
    p_open.add_argument("--slug", required=True)
    p_open.add_argument("--track", required=True)
    p_open.add_argument("--summary", required=True)
    p_open.add_argument("--rationale", required=True)
    p_open.add_argument("--applies", required=True)
    p_open.add_argument(
        "--seeded-question",
        action="append",
        default=[],
        help="repeat for multiple",
    )
    p_open.add_argument(
        "--tag", action="append", default=[], help="repeat for multiple"
    )
    p_open.add_argument("--estimate-cost-usd", type=float, required=True)
    p_open.add_argument("--estimate-wakes", type=int, required=True)
    p_open.add_argument(
        "--estimate-wall-clock-hours", type=float, required=True
    )
    p_open.add_argument(
        "--estimate-wake-time-hours", type=float, required=True
    )
    p_open.add_argument("--weight", type=float, default=0.5)
    p_open.add_argument(
        "--id-override",
        default=None,
        help="(test-only) skip mint; use this id verbatim",
    )

    # close — minimal CLI surface; closes require ledger access,
    # which is wired by the substrate caller. This stub prints a
    # message describing what would happen; production wires its own
    # close runner. We keep the surface here for help-text discovery.
    p_close = sub.add_parser(
        "close", help="close a scoped deliverable (requires runtime ledger)"
    )
    p_close.add_argument("--id", required=True, dest="deliverable_id")
    p_close.add_argument("--drift-reason", default=None)
    p_close.add_argument("--model", default="claude-opus-4-7")

    # cite — write M2 into a wake report
    p_cite = sub.add_parser("cite", help="write M2 deliverable into a wake report")
    p_cite.add_argument("--id", required=True, dest="deliverable_id")
    p_cite.add_argument("--report", required=True, type=Path)

    # set-m1
    p_m1 = sub.add_parser(
        "set-m1", help="write a track's active-deliverable.yaml (M1)"
    )
    p_m1.add_argument("--id", required=True, dest="deliverable_id")
    p_m1.add_argument("--track-state-dir", required=True, type=Path)

    # clear-m1
    p_clear = sub.add_parser(
        "clear-m1", help="remove a track's active-deliverable.yaml"
    )
    p_clear.add_argument("--track-state-dir", required=True, type=Path)

    # list
    p_list = sub.add_parser("list", help="list deliverables (JSON)")
    p_list.add_argument("--track", default=None)
    p_list.add_argument("--status", default=None)
    p_list.add_argument("--shape", default=None, choices=("scoped", "ambient"))

    return p


def main(argv: Optional[Iterable[str]] = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)

    if args.cmd == "open":
        if args.id_override is not None:
            id_minter = lambda _slug: args.id_override  # type: ignore[misc]
        else:
            # Production: caller must wire scry_mint_with_check. The
            # bare CLI cannot mint without an MCP context.
            print(
                json.dumps({
                    "error": (
                        "open requires --id-override on the bare CLI; "
                        "production callers wire scry_mint_with_check"
                    )
                }),
                file=sys.stderr,
            )
            return 2
        marker = open_scoped(
            slug=args.slug,
            summary=args.summary,
            rationale=args.rationale,
            applies=args.applies,
            seeded_questions=list(args.seeded_question),
            tags=list(args.tag),
            track=args.track,
            estimate_cost_usd=args.estimate_cost_usd,
            estimate_wakes=args.estimate_wakes,
            estimate_wall_clock_hours=args.estimate_wall_clock_hours,
            estimate_wake_time_hours=args.estimate_wake_time_hours,
            weight=args.weight,
            id_minter=id_minter,
        )
        print(json.dumps({"id": marker.id, "status": marker.status}))
        return 0

    if args.cmd == "close":
        print(
            json.dumps({
                "error": (
                    "close requires a runtime ledger; invoke "
                    "close_scoped_cli() from a Python runner instead"
                )
            }),
            file=sys.stderr,
        )
        return 2

    if args.cmd == "cite":
        path = cite_in_report(
            args.deliverable_id, report_path=args.report
        )
        print(json.dumps({"report": str(path), "id": args.deliverable_id}))
        return 0

    if args.cmd == "set-m1":
        path = set_m1(
            args.deliverable_id, track_state_dir=args.track_state_dir
        )
        print(json.dumps({"path": str(path), "id": args.deliverable_id}))
        return 0

    if args.cmd == "clear-m1":
        removed = clear_m1(args.track_state_dir)
        print(json.dumps({"removed": removed}))
        return 0

    if args.cmd == "list":
        summaries = list_deliverables(
            track=args.track,
            status=args.status,
            shape=args.shape,
        )
        print(json.dumps([s.to_dict() for s in summaries], indent=2))
        return 0

    parser.error(f"unknown cmd {args.cmd!r}")
    return 2  # unreachable; parser.error exits


__all__ = [
    "CLIError",
    "DeliverableSummary",
    "IdMinter",
    "cite_in_report",
    "clear_m1",
    "close_scoped_cli",
    "list_deliverables",
    "main",
    "open_scoped",
    "set_m1",
]
