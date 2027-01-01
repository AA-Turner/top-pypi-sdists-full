# @scry.bind impl~ca010006 design.transcript-cost-aggregator~748c9396
"""Aggregator orchestrator + CLI entrypoint.

Per design §3 "Per-transcript pass" + §6 "Why standalone, not a
wake": this module exists to wire parser + ledger + pricing into
a single callable that can be invoked either programmatically
(e.g. from the wake-end hook) or as a standalone Python process
(``python -m agent.runtime.cost_aggregator <wake_dir>``).

Phase 1 surface:

  ``process_wake(wake_dir, *, deliverable_id=None,
                 tenant_id='internal', ledger=None,
                 started_at=None, ended_at=None,
                 track=None) -> WakeCostRow``
    Parse one wake's transcript.jsonl, compute cost, upsert one
    ledger row, return the row. The wake_dir's basename is used
    as the wake_id; the parent dir's basename as the track (both
    overridable). started_at/ended_at default to file mtimes if
    not provided.

Future shape (Phase 2, per directive's acceptance criteria):

  ``backfill(root) -> Iterator[WakeCostRow]``
    Walk every wake dir under ``agent/runtime/wakes/`` and
    process each. Idempotent via the compound
    ``(wake_id, track)`` PK on ``wake_cost``.

The aggregator does not attribute wakes to deliverables itself —
that's the deliverable primitive's c_attribution + d_ambient.
The caller (typically the wake-end hook) provides
deliverable_id, or it stays NULL until a later attribution pass
sets it via ``SqliteLedger.set_deliverable_id``.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator, Optional

from .ledger import SqliteLedger, WakeCostRow
from .parser import TranscriptParseError, parse_transcript


class AggregatorError(Exception):
    """Aggregator-level errors distinct from parser errors."""


# ------------------------------------------------------------------
# Backfill — design §3 "Run modes" + §9 q9 "Backfill scope"
# ------------------------------------------------------------------


# The historical single-track layout (pre per-track wakes) lives at
# ``agent/runtime/wakes/<wake-id>/transcript.jsonl`` with no track
# segment.  All such transcripts came from the single "main" track of
# the day, so backfill records them under this label.
LEGACY_TRACK_LABEL = "reflect-main"

# Per design §3, "current" per-track layout is
# ``agent/runtime/wakes/<track>/<wake-id>/transcript.jsonl``.  We
# detect "is this a wake dir?" by the presence of transcript.jsonl;
# any other layout would not parse anyway.


@dataclass(frozen=True)
class BackfillRow:
    """Per-transcript backfill result for tooling / progress reporting.

    Carries enough information for a wrapping script to summarize what
    happened, without forcing the caller to thread a callback through.
    """

    wake_id: str
    track: str
    transcript_path: Path
    status: str                       # "ok" | "skipped" | "error"
    cost_usd: Optional[float] = None  # None = unknown model
    assistant_turns: int = 0
    error: Optional[str] = None


def _now_iso() -> str:
    return datetime.now(tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _mtime_iso(path: Path) -> str:
    """File mtime as ISO 8601 UTC. Used as a last-resort started_at."""
    dt = datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc)
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def process_wake(
    wake_dir: Path,
    *,
    deliverable_id: Optional[str] = None,
    tenant_id: str = "internal",
    ledger: Optional[SqliteLedger] = None,
    started_at: Optional[str] = None,
    ended_at: Optional[str] = None,
    track: Optional[str] = None,
    wake_id: Optional[str] = None,
    transcript_filename: str = "transcript.jsonl",
) -> WakeCostRow:
    """Parse one wake dir and upsert its ledger row.

    Arguments:
      wake_dir            — path to the per-wake directory
                            containing ``transcript.jsonl``.
      deliverable_id      — optional attribution. NULL is fine
                            for Phase 1 (attribution may resolve
                            later via ``set_deliverable_id``).
      tenant_id           — defaults to ``'internal'`` for
                            reflection's own traffic.
      ledger              — SqliteLedger instance to write into.
                            If None, returns the row WITHOUT
                            persisting (useful for dry-runs and
                            tests).
      started_at/ended_at — ISO 8601 UTC strings. Default to the
                            transcript file's mtime.
      track / wake_id     — defaults derived from the dir layout
                            (parent dir = track, dir name =
                            wake_id), but caller can override.

    Returns the WakeCostRow that was (or would have been) written.
    """
    wake_dir = Path(wake_dir)
    transcript = wake_dir / transcript_filename
    if not transcript.exists():
        raise AggregatorError(
            f"no transcript at {transcript}; cannot aggregate"
        )

    usage = parse_transcript(transcript)

    if wake_id is None:
        wake_id = wake_dir.name
    if track is None:
        track = wake_dir.parent.name

    file_iso = _mtime_iso(transcript)
    if started_at is None:
        started_at = file_iso
    if ended_at is None:
        ended_at = file_iso

    row = WakeCostRow(
        wake_id=wake_id,
        track=track,
        tenant_id=tenant_id,
        deliverable_id=deliverable_id,
        started_at=started_at,
        ended_at=ended_at,
        primary_model=usage.primary_model,
        input_tokens=usage.input_tokens,
        cache_creation_5m_tokens=usage.cache_creation_5m_tokens,
        cache_creation_1h_tokens=usage.cache_creation_1h_tokens,
        cache_read_tokens=usage.cache_read_tokens,
        output_tokens=usage.output_tokens,
        assistant_turns=usage.assistant_turns,
        peak_context_tokens=usage.peak_context_tokens,
        cost_usd=usage.cost_usd,
        computed_at=_now_iso(),
        transcript_present=True,
    )

    if ledger is not None:
        ledger.upsert(row)
    return row


def _iter_wake_dirs(root: Path) -> Iterator[tuple[Path, str]]:
    """Yield ``(wake_dir, track)`` pairs under ``root``.

    Discovery rule (design §3): a directory is a "wake dir" iff it
    contains a ``transcript.jsonl``.  Two layouts are observed:

      - Legacy: ``<root>/<wake-id>/transcript.jsonl`` — single track
        history, labeled :data:`LEGACY_TRACK_LABEL`.
      - Current: ``<root>/<track>/<wake-id>/transcript.jsonl`` — the
        per-track layout the dispatcher writes today.

    The walker yields in stable lexicographic order so backfill
    output is reproducible.  Directories whose name does not look
    like a wake id (no leading ``20``) are skipped — defensive
    against accidental tooling directories under ``wakes/``.
    """
    if not root.exists() or not root.is_dir():
        return
    # Stable order across operating systems.
    for top in sorted(root.iterdir()):
        if not top.is_dir():
            continue
        # Legacy: top itself is the wake dir.
        legacy_transcript = top / "transcript.jsonl"
        if legacy_transcript.exists():
            if top.name.startswith("20"):
                yield (top, LEGACY_TRACK_LABEL)
            continue
        # Current: top is a track dir; its children are wake dirs.
        for child in sorted(top.iterdir()):
            if not child.is_dir():
                continue
            if not child.name.startswith("20"):
                continue
            if (child / "transcript.jsonl").exists():
                yield (child, top.name)


def backfill(
    root: Path = Path("agent/runtime/wakes"),
    *,
    tenant_id: str = "internal",
    ledger: Optional[SqliteLedger] = None,
    since: Optional[str] = None,
) -> Iterator[BackfillRow]:
    """Walk every surviving wake dir under ``root`` and aggregate.

    Per design §3 "Backfill mode" + §9 q9 "Backfill scope": the same
    ``process_wake`` runs in a loop, idempotent via the compound
    ``(wake_id, track)`` PK on ``wake_cost``.  Re-running over the
    same root is a no-op (the upsert refreshes ``computed_at`` but
    the keyed row stays singular).

    Arguments:
      root        — directory to walk; defaults to ``agent/runtime/wakes``.
      tenant_id   — passed through to each row (Phase 1: always
                    ``'internal'`` for reflection's own traffic).
      ledger      — SqliteLedger to write into.  None ⇒ dry-run; rows
                    are still computed and yielded so a caller can
                    summarize, just not persisted.
      since       — optional ISO 8601 prefix; skip transcripts whose
                    dir name (the wake id, which is itself an ISO
                    timestamp) compares lexicographically less than
                    this string.  Cheap, no per-file mtime stat needed.

    Yields a :class:`BackfillRow` per wake dir encountered.  Status:
      - ``"ok"``      — row computed (and persisted, if ledger given).
      - ``"skipped"`` — wake id lexicographically pre-``since``.
      - ``"error"``   — parse or aggregation failed; ``error`` set.
    """
    for wake_dir, track in _iter_wake_dirs(root):
        wake_id = wake_dir.name
        if since is not None and wake_id < since:
            yield BackfillRow(
                wake_id=wake_id,
                track=track,
                transcript_path=wake_dir / "transcript.jsonl",
                status="skipped",
            )
            continue
        try:
            row = process_wake(
                wake_dir,
                tenant_id=tenant_id,
                ledger=ledger,
                track=track,
            )
        except (AggregatorError, TranscriptParseError) as exc:
            yield BackfillRow(
                wake_id=wake_id,
                track=track,
                transcript_path=wake_dir / "transcript.jsonl",
                status="error",
                error=str(exc),
            )
            continue
        yield BackfillRow(
            wake_id=row.wake_id,
            track=row.track,
            transcript_path=wake_dir / "transcript.jsonl",
            status="ok",
            cost_usd=row.cost_usd,  # may be None for unknown models
            assistant_turns=row.assistant_turns,
        )


# ------------------------------------------------------------------
# Estimator-corpus backfill (ambient buckets) — bridge wake_cost
# → estimator_corpus so the cost estimator returns non-empty
# percentile ranges from substrate-internal history.
#
# Follows the followup decision recorded
# 2026-05-21T06-36Z (option 1: per-track ISO-week ambient
# buckets).  Each bucket aggregates the wake_cost rows for one
# (track, ISO-year, ISO-week) into a single estimator_corpus row
# with source='ambient_internal' and a lower corpus_weight (0.5)
# to mark it as a coarse, synthetic signal — not a real
# deliverable close-out.
#
# Idempotent: the corpus row id is deterministic over
# (track, iso_year, iso_week), so re-running this backfill
# upserts the same rows.
# ------------------------------------------------------------------


# Lower than 1.0 so that a real (deliverable-closed) row outweighs an
# ambient bucket of the same scope_label in the estimator's eventual
# weighted-percentile path. Phase 1 percentile-by-rank ignores
# corpus_weight; this is forward signal.
AMBIENT_CORPUS_WEIGHT = 0.5

# Source enum value carried on every ambient-bucket row.  Distinct
# from the standard sources ('internal' = deliverable close-out;
# 'gateway_customer' = customer-traffic close-out) so callers can
# slice ambient vs. real-close-out rows trivially.
AMBIENT_SOURCE = "ambient_internal"


def _iso_year_week(ts: str) -> tuple[int, int]:
    """Return (iso_year, iso_week) for an ISO 8601 ``...Z`` timestamp.

    Falls back to (0, 0) when the timestamp is unparseable — the
    caller treats this as a sentinel and groups all such rows
    together so they remain visible (rather than silently dropped).
    """
    try:
        dt = _parse_iso_utc_local(ts) if ts else None
    except Exception:
        dt = None
    if dt is None:
        return (0, 0)
    cal = dt.isocalendar()
    return (int(cal[0]), int(cal[1]))


def _parse_iso_utc_local(text: str) -> datetime:
    """Local ISO parser — independent of ledger.py to avoid the
    coupling overhead.  Mirrors that module's convention.
    """
    raw = text.strip()
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    dt = datetime.fromisoformat(raw)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _iso_week_closed_at(iso_year: int, iso_week: int) -> str:
    """Return an ISO 8601 'Z' timestamp at the end of (iso_year,
    iso_week).  Used as the corpus row's ``closed_at`` so estimator
    recency-sort behaves naturally over ambient buckets.

    (0, 0) — the unparseable-timestamp sentinel — maps to the
    epoch, surfacing those rows as oldest.
    """
    if iso_year == 0 and iso_week == 0:
        return "1970-01-01T00:00:00Z"
    try:
        # ISO weeks: Monday is day 1.  Take Sunday (day 7), 23:59:59Z.
        dt = datetime.fromisocalendar(iso_year, iso_week, 7).replace(
            hour=23, minute=59, second=59, tzinfo=timezone.utc
        )
    except Exception:
        return "1970-01-01T00:00:00Z"
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass(frozen=True)
class AmbientBucketRow:
    """One (track, iso_year, iso_week) bucket of wake_cost rows.

    Materialized as an ``estimator_corpus`` row by
    :func:`backfill_estimator_corpus`.
    """

    track: str
    iso_year: int
    iso_week: int
    scope_label: str
    cost_usd: float
    wakes: int
    wall_clock_hours: float
    tokens_input: int
    tokens_output: int
    turns: int
    closed_at: str
    primary_model: Optional[str]


def _classify_track_scope(track: str) -> str:
    """Classify a track name into a SCOPE_TAXONOMY label.

    Defers to the cost_estimator's classifier; ``track`` is used
    verbatim as the scope_text input.  Tracks whose names match no
    keyword fall through to ``'other'`` — a safe-but-low-signal
    bucket per the classifier's own contract.

    Import is deferred to keep cost_aggregator independent of
    cost_estimator at module-load time.
    """
    # Local import: avoids a hard dependency between the aggregator
    # (which can stand alone for ledger-only use) and the estimator
    # (which is only needed when we are publishing to the corpus).
    from agent.runtime.cost_estimator.classifier import classify_scope

    return classify_scope(track).label


def backfill_estimator_corpus(
    ledger_db: Path = Path("agent/runtime/state.db"),
    corpus_db: Optional[Path] = None,
    *,
    tenant_id: str = "internal",
    dry_run: bool = False,
) -> dict:
    """Aggregate wake_cost rows into ambient estimator_corpus buckets.

    For every (track, iso_year, iso_week) cell observed in
    ``wake_cost``, computes one ``estimator_corpus`` row with
    ``source='ambient_internal'`` and ``corpus_weight=0.5``.
    Idempotent: row ids are deterministic over the bucket key.

    Arguments:
      ledger_db   — Path to the sqlite DB carrying ``wake_cost``.
      corpus_db   — Path to the sqlite DB carrying
                    ``estimator_corpus``.  ``None`` defaults to
                    ``ledger_db`` (same file; the standard layout).
      tenant_id   — Tenant id to hash into ``tenant_id_hash``.
                    Phase 1 substrate-internal: ``'internal'``.
      dry_run     — Compute the buckets but do not write.  Caller
                    receives the bucket count + total cost in the
                    return value either way.

    Returns a summary dict::

        {
          "buckets":        int,   # number of ambient rows materialized
          "wake_rows_seen": int,   # wake_cost rows aggregated
          "total_cost_usd": float, # sum of bucket cost (== sum of wake cost)
          "by_label":       {label: count},
          "dry_run":        bool,
        }
    """
    # Import here to avoid the cost-estimator dep at the cost-
    # aggregator's module-load time.
    from agent.runtime.cost_estimator.corpus import (
        CorpusRow,
        SqliteCorpus,
        hash_tenant_id,
    )

    if corpus_db is None:
        corpus_db = ledger_db

    # Aggregate directly with a SQL GROUP BY where possible; iso-week
    # cannot be computed in pure sqlite so we read raw rows and bucket
    # in Python.
    import sqlite3

    src_conn = sqlite3.connect(str(ledger_db))
    cur = src_conn.execute(
        """
        SELECT track, started_at, ended_at, cost_usd,
               input_tokens, output_tokens, assistant_turns,
               primary_model
        FROM wake_cost
        """
    )

    buckets: dict[tuple[str, int, int], dict] = {}
    wake_rows_seen = 0
    for r in cur.fetchall():
        wake_rows_seen += 1
        track, started_at, ended_at, cost_usd = r[0], r[1], r[2], r[3]
        input_tokens, output_tokens, turns = r[4] or 0, r[5] or 0, r[6] or 0
        primary_model = r[7]
        iso_year, iso_week = _iso_year_week(ended_at or started_at or "")
        key = (track, iso_year, iso_week)
        # Wall-clock seconds for this wake (best-effort; defaults to 0).
        wall_secs = 0.0
        try:
            if started_at and ended_at:
                wall_secs = max(
                    0.0,
                    (
                        _parse_iso_utc_local(ended_at)
                        - _parse_iso_utc_local(started_at)
                    ).total_seconds(),
                )
        except Exception:
            wall_secs = 0.0
        b = buckets.setdefault(
            key,
            {
                "cost_usd": 0.0,
                "wakes": 0,
                "wall_secs": 0.0,
                "tokens_input": 0,
                "tokens_output": 0,
                "turns": 0,
                "models": {},  # model → row count
            },
        )
        b["cost_usd"] += float(cost_usd or 0.0)
        b["wakes"] += 1
        b["wall_secs"] += wall_secs
        b["tokens_input"] += int(input_tokens)
        b["tokens_output"] += int(output_tokens)
        b["turns"] += int(turns)
        if primary_model:
            b["models"][primary_model] = b["models"].get(primary_model, 0) + 1
    src_conn.close()

    # Materialize buckets.
    tenant_hash = hash_tenant_id(tenant_id)
    published_at = _now_iso()

    by_label: dict[str, int] = {}
    total_cost = 0.0
    corpus_rows: list[CorpusRow] = []
    for (track, iso_year, iso_week), agg in sorted(buckets.items()):
        scope_label = _classify_track_scope(track)
        by_label[scope_label] = by_label.get(scope_label, 0) + 1
        total_cost += agg["cost_usd"]
        scope_summary = (
            f"{track} ambient bucket — ISO {iso_year}-W{iso_week:02d} "
            f"({agg['wakes']} wakes)"
        )
        # Stable, deterministic id so re-runs upsert in place.
        row_id = f"ambient.{track}.{iso_year}-W{iso_week:02d}"
        # Pick the most-frequent model for the bucket; ties broken by
        # alphabetic order (deterministic).
        if agg["models"]:
            primary_model = sorted(
                agg["models"].items(), key=lambda kv: (-kv[1], kv[0])
            )[0][0]
        else:
            primary_model = None
        corpus_rows.append(
            CorpusRow(
                id=row_id,
                source=AMBIENT_SOURCE,
                node_id=None,
                tenant_id_hash=tenant_hash,
                scope_label=scope_label,
                scope_summary=scope_summary,
                cost_usd=round(agg["cost_usd"], 6),
                wakes=int(agg["wakes"]),
                wall_clock_hours=round(agg["wall_secs"] / 3600.0, 4),
                wake_time_hours=None,  # not tracked separately in ledger
                turns=int(agg["turns"]),
                tokens_input=int(agg["tokens_input"]),
                tokens_output=int(agg["tokens_output"]),
                model=primary_model,
                closed_at=_iso_week_closed_at(iso_year, iso_week),
                published_at=published_at,
                key_owner="reflect",
                corpus_weight=AMBIENT_CORPUS_WEIGHT,
            )
        )

    if not dry_run:
        corpus = SqliteCorpus(corpus_db)
        try:
            for row in corpus_rows:
                corpus.upsert(row)
        finally:
            corpus.close()

    return {
        "buckets": len(corpus_rows),
        "wake_rows_seen": wake_rows_seen,
        "total_cost_usd": round(total_cost, 4),
        "by_label": by_label,
        "dry_run": dry_run,
    }


# ------------------------------------------------------------------
# Wake-end hook — design §3 "Run modes" + followup
# 2026-05-20T12-50-00Z-wake-end-hook-wire-cost-aggregator
# ------------------------------------------------------------------


# Environment variable that gates the auto-hook. Default off; the
# wake-end caller checks this so a misconfigured ledger / aggregator
# bug never crashes wake exit during initial rollout. Flip to ``1``
# in the dispatcher's environment once smoke evidence accumulates.
HOOK_ENV_VAR = "COST_AGGREGATOR_AUTOHOOK"


def process_wake_from_hook(
    wake_dir: Path,
    *,
    track: str,
    wake_id: str,
    db_path: Path,
    started_at: Optional[str] = None,
    ended_at: Optional[str] = None,
    tenant_id: str = "internal",
    deliverable_id: Optional[str] = None,
    env: Optional[dict] = None,
) -> Optional[WakeCostRow]:
    """Wake-end hook entrypoint — env-gated, never raises.

    Designed for ``wake.py``'s ``finally:`` exit path: if the env var
    is unset, returns None immediately. If set, runs the aggregator
    against the wake_dir, upserts one row into ``db_path``, and
    returns the row. ANY exception is swallowed and a warning is
    printed to stderr — the wake's exit path must never crash from
    a ledger problem.

    Arguments:
      wake_dir       — directory containing ``transcript.jsonl``.
      track          — REFLECT_TRACK at wake-end.
      wake_id        — wake id string (matches the wake dir's name).
      db_path        — path to the sqlite ledger DB (typically
                       ``agent/runtime/state.db``).
      started_at /
      ended_at       — ISO 8601 UTC strings; falls back to file
                       mtime if omitted.
      env            — environment dict (defaults to ``os.environ``);
                       injection seam for tests.

    Returns the WakeCostRow if the hook fired and a row was
    upserted; None if the hook is disabled or any error occurred.
    """
    import os

    if env is None:
        env = os.environ
    if env.get(HOOK_ENV_VAR) != "1":
        return None

    ledger: Optional[SqliteLedger] = None
    try:
        ledger = SqliteLedger(Path(db_path))
        row = process_wake(
            Path(wake_dir),
            deliverable_id=deliverable_id,
            tenant_id=tenant_id,
            ledger=ledger,
            started_at=started_at,
            ended_at=ended_at,
            track=track,
            wake_id=wake_id,
        )
        return row
    except Exception as exc:  # noqa: BLE001 - exit-path guard
        import sys
        print(
            f"⚠️  cost_aggregator wake-end hook failed (non-fatal): "
            f"{exc}",
            file=sys.stderr,
        )
        return None
    finally:
        if ledger is not None:
            try:
                ledger.close()
            except Exception:  # noqa: BLE001 - exit-path guard
                pass


def _cli_main(argv: Optional[list[str]] = None) -> int:
    """``python -m agent.runtime.cost_aggregator`` entrypoint.

    Two modes:

      - Single: ``python -m agent.runtime.cost_aggregator <wake_dir>``
        processes one wake dir, prints the resulting row.
      - Backfill: ``python -m agent.runtime.cost_aggregator
        --backfill [--root <dir>] [--since <prefix>]`` walks every
        wake dir under ``--root`` (defaults to
        ``agent/runtime/wakes``) and upserts a ledger row per
        transcript.  Idempotent on the wake_id PRIMARY KEY.

    Backfill prints a one-line summary per processed wake dir, plus
    a final tally on stderr (so stdout stays parseable as JSONL).
    """
    import argparse
    import json
    import sys

    parser = argparse.ArgumentParser(
        prog="cost_aggregator",
        description="Parse wake transcripts and upsert cost-ledger "
        "rows (single or backfill).",
    )
    parser.add_argument(
        "wake_dir",
        type=Path,
        nargs="?",
        default=None,
        help="Path to a per-wake dir (contains transcript.jsonl). "
        "Omit when --backfill is given.",
    )
    parser.add_argument(
        "--backfill",
        action="store_true",
        help="Walk every wake dir under --root and aggregate each.",
    )
    parser.add_argument(
        "--backfill-estimator-corpus",
        action="store_true",
        help="Aggregate existing wake_cost rows into ambient "
        "estimator_corpus buckets (one per track × ISO-week). "
        "Idempotent; safe to re-run. Bridges the populated cost "
        "ledger to the empty estimator corpus.",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path("agent/runtime/wakes"),
        help="Backfill root (default: agent/runtime/wakes).",
    )
    parser.add_argument(
        "--since",
        default=None,
        help="Backfill: skip wake dirs whose id sorts < this "
        "prefix (e.g. 2026-05-01).",
    )
    parser.add_argument(
        "--deliverable-id",
        default=None,
        help="Single mode: attribute the wake to this deliverable id.",
    )
    parser.add_argument(
        "--tenant-id",
        default="internal",
        help="Tenant id (Phase 1 default 'internal').",
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=Path("agent/runtime/state.db"),
        help="Path to the sqlite ledger DB.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Compute but do not write to the DB.",
    )
    args = parser.parse_args(argv)

    # Argument coherence.
    modes = [args.backfill, args.backfill_estimator_corpus]
    if sum(bool(m) for m in modes) > 1:
        print(
            "aggregator: --backfill and --backfill-estimator-corpus "
            "are mutually exclusive",
            file=sys.stderr,
        )
        return 2
    if (args.backfill or args.backfill_estimator_corpus) and args.wake_dir is not None:
        print(
            "aggregator: backfill modes and wake_dir are mutually exclusive",
            file=sys.stderr,
        )
        return 2
    if (
        not args.backfill
        and not args.backfill_estimator_corpus
        and args.wake_dir is None
    ):
        print(
            "aggregator: provide wake_dir, --backfill, or "
            "--backfill-estimator-corpus",
            file=sys.stderr,
        )
        return 2

    # The estimator-corpus backfill manages its own DB connections;
    # only the wake-aggregation paths need a SqliteLedger here.
    ledger: Optional[SqliteLedger] = None
    if not args.dry_run and not args.backfill_estimator_corpus:
        ledger = SqliteLedger(args.db)

    try:
        if args.backfill_estimator_corpus:
            summary = backfill_estimator_corpus(
                ledger_db=args.db,
                corpus_db=args.db,
                tenant_id=args.tenant_id,
                dry_run=args.dry_run,
            )
            print(json.dumps(summary, indent=2))
            rc = 0
        elif args.backfill:
            ok = err = skipped = 0
            total_cost = 0.0
            for row in backfill(
                args.root,
                tenant_id=args.tenant_id,
                ledger=ledger,
                since=args.since,
            ):
                if row.status == "ok":
                    ok += 1
                    if row.cost_usd is not None:
                        total_cost += row.cost_usd
                elif row.status == "skipped":
                    skipped += 1
                else:
                    err += 1
                print(json.dumps(
                    {
                        "wake_id":         row.wake_id,
                        "track":           row.track,
                        "status":          row.status,
                        "cost_usd":        row.cost_usd,
                        "assistant_turns": row.assistant_turns,
                        "error":           row.error,
                    },
                ))
            print(
                f"backfill: ok={ok} skipped={skipped} error={err} "
                f"total_cost_usd={total_cost:.4f}",
                file=sys.stderr,
            )
            rc = 0 if err == 0 else 1
        else:
            row = process_wake(
                args.wake_dir,
                deliverable_id=args.deliverable_id,
                tenant_id=args.tenant_id,
                ledger=ledger,
            )
            print(json.dumps(
                {
                    "wake_id":           row.wake_id,
                    "track":             row.track,
                    "deliverable_id":    row.deliverable_id,
                    "primary_model":     row.primary_model,
                    "cost_usd":          row.cost_usd,
                    "assistant_turns":   row.assistant_turns,
                    "input_tokens":      row.input_tokens,
                    "output_tokens":     row.output_tokens,
                    "cache_read_tokens": row.cache_read_tokens,
                },
                indent=2,
            ))
            rc = 0
    except (AggregatorError, TranscriptParseError) as exc:
        print(f"aggregator: {exc}", file=sys.stderr)
        rc = 1
    finally:
        if ledger:
            ledger.close()
    return rc


if __name__ == "__main__":  # pragma: no cover
    import sys
    sys.exit(_cli_main())


__all__ = [
    "AggregatorError",
    "AMBIENT_CORPUS_WEIGHT",
    "AMBIENT_SOURCE",
    "AmbientBucketRow",
    "BackfillRow",
    "HOOK_ENV_VAR",
    "LEGACY_TRACK_LABEL",
    "backfill",
    "backfill_estimator_corpus",
    "process_wake",
    "process_wake_from_hook",
]
