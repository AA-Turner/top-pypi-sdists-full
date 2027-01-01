"""
@scry.entry
id: code.read-mirror-daemon~aa04717a
kind: code
status: active
weight: 0.6
tags:
  - "read-mirror"
  - "topic:read-mirror"
  - "customer-instance"
  - "topic:customer-instance"
  - "dashboard"
  - "topic:dashboard"
  - "reflecttech"
  - "reflecttech.ai"
  - "topic:dogfood"
  - "dogfood"
  - "topic:event-ingest"
  - "event-ingest"
  - "heartbeat-log"
  - "scope:substrate"
  - "kind:code"
summary: >
  Read-mirror dogfood daemon. Tails the substrate's heartbeat log
  and ships wake.completed events into the same D1 schema customer
  dashboards will consume. Phase 1 read-only — never mutates
  substrate state. Posts to a placeholder endpoint when the
  REFLECT_READ_MIRROR_TOKEN env var is set; otherwise appends
  events to a local jsonl file. Per design.customer-reflect-
  instance-ux~e77a6311 §7, stage 1 (read-mirror Phase 1). Also:
  read-mirror, event ingest, dashboard event feed, wake.completed,
  D1 ingest, dogfood, heartbeat log tail, substrate read-only.
rationale: >
  Catches dashboard bugs against real substrate volume from day
  one without betting the originator's primary workflow on an
  unfinished UI.
applies: starting/stopping the read-mirror daemon, debugging missed events, evolving the event schema, wiring the dashboard ingest endpoint
seeded_questions:
  - "What does read_mirror_daemon.py do?"
  - "Where does the read-mirror daemon ship events?"
  - "How is the read-mirror cursor persisted?"
  - "read-mirror Phase 1 dogfood daemon"
@scry.entry.end
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path
from typing import Optional

from agent.lib.scry_path import resolve_heartbeat_log
from agent.lib.roots import instance_root

try:
    import yaml  # type: ignore
except ImportError:
    yaml = None  # type: ignore

try:
    import requests  # type: ignore
except ImportError:
    requests = None  # type: ignore


# Paths are anchored relative to the reflection working directory.
REPO_ROOT = instance_root()
HEARTBEAT_LOG = resolve_heartbeat_log(REPO_ROOT)
TRACKS_DIR = REPO_ROOT / "agent/runtime/tracks"
REPORTS_DIR = REPO_ROOT / "agent/reports"
DELIVERABLES_DIR = REPO_ROOT / "agent/deliverables"
EVENTS_DIR = REPO_ROOT / "agent/runtime/events"
STATE_FILE = REPO_ROOT / "agent/runtime/state/read-mirror.yaml"
LOCAL_EVENTS = REPO_ROOT / "agent/runtime/state/read-mirror-events.jsonl"
# Event kinds we tail from EVENTS_DIR and forward to D1. Other event kinds
# in the jsonl (track.running, wake.started, etc.) are ignored here —
# wake.completed comes via heartbeat-log tail.
#
# wake.log_line: per-line stream from _print_event in wake.py, the same
# verbatim 🧠/💭/🔧 prefixes shown by `reflect dashboard` TUI and
# `wake session`. Powers the dashboard LiveTailPanel; contract agreed
# with dashboard-worker 2026-05-21.
INBOX_EVENT_KINDS = {"inbox.delivered", "inbox.consumed", "wake.log_line"}
# Cursor for deliverable-event diffing: maps deliverable_id → content
# fingerprint so subsequent scans can identify minted vs transitioned
# vs closed/abandoned files.
DELIVERABLES_STATE_FILE = (
    REPO_ROOT / "agent/runtime/state/read-mirror-deliverables.yaml"
)
# Worker bearer-authed ingest path is /api/events/ingest (mounted in
# the typed /api/* router); /events/ingest at the bare path was the
# pre-router placeholder.
INGEST_ENDPOINT = "https://prmichaelsen.reflecttech.ai/api/events/ingest"
# Canonical track-registry sync endpoint. Same bearer as event ingest.
# Pushes the substrate's authoritative track list so the dashboard's
# Overview/Tracks pages count from the real track set instead of from
# events.track (which is contaminated with wake-report slugs because
# the heartbeat-log writer's convention writes the wake slug, not the
# track name). See dashboard-worker followup 2026-05-21T12-33-10Z and
# dashboard-worker D1 migration 0007.
TRACKS_SYNC_ENDPOINT = (
    "https://prmichaelsen.reflecttech.ai/api/tracks/sync"
)
# Canonical decision-log sync endpoint. Mirrors P11 protocol — each
# track's state/decisions.{yaml,jsonl} pair is flattened into a
# {track, decision_id, summary, rationale, decided_at, supersedes,
# active} list and POSTed. Same bearer as event ingest.
DECISIONS_SYNC_ENDPOINT = (
    "https://prmichaelsen.reflecttech.ai/api/decisions/sync"
)
# Canonical instance_id for the originator's own substrate as it
# appears in the dashboard D1 (seed 0001_dogfood_prmichaelsen).
INSTANCE_ID = "inst_dogfood_prmichaelsen_01"
SCHEMA_VERSION = 1
POLL_INTERVAL_S = 5.0
# How often to push the canonical track list. Cheap (one POST per
# interval; the endpoint is upsert-idempotent), but no need to spam.
TRACKS_SYNC_INTERVAL_S = 300.0
# Same cadence for decisions; cheap upsert-idempotent.
DECISIONS_SYNC_INTERVAL_S = 300.0
# Cadence for deliverable scan + diff. The marker filesystem
# changes slowly (deliverables open/close on wake boundaries) so
# 60s is plenty.
DELIVERABLES_SCAN_INTERVAL_S = 60.0
# Per-event report body cap so a runaway 200KB report doesn't blow
# out a D1 row. The dashboard's Reports surface is meant to render
# the full body; this is a safety stop, not a feature.
REPORT_BODY_MAX_CHARS = 200_000


def load_state() -> dict:
    if not STATE_FILE.exists():
        return {"last_offset": 0, "shipped_count": 0, "local_count": 0}
    if yaml is None:
        # Conservative fall-back parser; the file is tiny + simple.
        text = STATE_FILE.read_text()
        out: dict = {}
        for ln in text.splitlines():
            if ":" in ln and not ln.strip().startswith("#"):
                k, _, v = ln.partition(":")
                v = v.strip()
                try:
                    out[k.strip()] = int(v)
                except ValueError:
                    out[k.strip()] = v
        return {
            "last_offset": int(out.get("last_offset", 0)),
            "shipped_count": int(out.get("shipped_count", 0)),
            "local_count": int(out.get("local_count", 0)),
        }
    loaded = yaml.safe_load(STATE_FILE.read_text()) or {}
    # Ensure required scalar keys exist; preserve inbox_events nested
    # dict and any other future keys verbatim.
    loaded.setdefault("last_offset", 0)
    loaded.setdefault("shipped_count", 0)
    loaded.setdefault("local_count", 0)
    return loaded


def save_state(state: dict) -> None:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    body = (
        f"# Read-mirror daemon cursor. Managed by read_mirror_daemon.py.\n"
        f"last_offset: {int(state.get('last_offset', 0))}\n"
        f"shipped_count: {int(state.get('shipped_count', 0))}\n"
        f"local_count: {int(state.get('local_count', 0))}\n"
    )
    inbox_events = state.get("inbox_events") or {}
    if isinstance(inbox_events, dict) and inbox_events.get("filename"):
        body += (
            f"inbox_events:\n"
            f"  filename: {inbox_events.get('filename')}\n"
            f"  offset: {int(inbox_events.get('offset', 0))}\n"
        )
    tmp = STATE_FILE.with_suffix(STATE_FILE.suffix + ".tmp")
    tmp.write_text(body)
    tmp.replace(STATE_FILE)


def _iso_to_unix(iso: str) -> int:
    """Convert ISO 8601 timestamp ('2026-05-21T12-06-07Z' or
    '2026-05-21T12:06:07Z') to unix seconds.

    Heartbeat lines use dash-separators in the time portion so the
    filename-friendly form sorts correctly on disk. Python's fromisoformat
    needs colons.
    """
    from datetime import datetime, timezone

    s = iso.rstrip("Z")
    # If the time portion uses dashes (...THH-MM-SS), swap them to colons.
    if "T" in s:
        date_part, time_part = s.split("T", 1)
        time_part = time_part.replace("-", ":")
        s = f"{date_part}T{time_part}"
    dt = datetime.fromisoformat(s).replace(tzinfo=timezone.utc)
    return int(dt.timestamp())


def parse_heartbeat_line(line: str) -> Optional[dict]:
    """Heartbeat format: ISO_timestamp \\t slug \\t status_or_count \\t report_path.

    Lines with status `skip` are heartbeat ticks where the wake
    consumed no work. They still represent a wake.completed in the
    dashboard's event model (the substrate woke, looked, slept). The
    status string lands in the payload so consumers can filter.

    Canonical event shape per the dashboard /api/events/ingest
    contract: {instance_id, at, kind, track, payload}.
    """
    parts = line.rstrip("\n").split("\t")
    if len(parts) < 4:
        return None
    iso, slug, status, report_path = parts[0], parts[1], parts[2], parts[3]
    try:
        at = _iso_to_unix(iso)
    except Exception:
        return None
    payload: dict = {
        "wake_id": f"wake_{at}_{slug[:6]}",
        "report_path": report_path,
        "status": status,
        "schema_version": SCHEMA_VERSION,
    }
    # Inline the full report body so the dashboard's Reports surface
    # renders complete content, not just a path + summary. The report
    # path in the heartbeat log is relative to REPO_ROOT.
    body = _load_report_body(report_path)
    if body is not None:
        payload["report_body"] = body
    return {
        "instance_id": INSTANCE_ID,
        "at": at,
        "kind": "wake.completed",
        "track": slug,
        "payload": payload,
    }


def _load_report_body(report_path: str) -> Optional[str]:
    """Read the report file referenced by a heartbeat row.

    Returns ``None`` for "no report on disk" (skip rows have ``-``
    as the report_path) so callers can decide whether to omit the
    field or include an empty string. Truncates at
    ``REPORT_BODY_MAX_CHARS`` defensively.
    """
    if not report_path or report_path == "-":
        return None
    # Heartbeat rows carry repo-relative paths; resolve from
    # REPO_ROOT. Absolute paths flow through unchanged.
    p = Path(report_path)
    if not p.is_absolute():
        p = REPO_ROOT / report_path
    try:
        text = p.read_text(encoding="utf-8", errors="replace")
    except (OSError, FileNotFoundError):
        return None
    if len(text) > REPORT_BODY_MAX_CHARS:
        text = text[:REPORT_BODY_MAX_CHARS] + "\n\n[…truncated by read-mirror]"
    return text


def ship_event(event: dict, token: Optional[str]) -> tuple[str, Optional[str]]:
    """Return ("shipped", None) or ("local", reason)."""
    if not token or requests is None:
        return ("local", "no_token" if not token else "no_requests")
    try:
        # Cloudflare blocks the default urllib/requests UA (error 1010) on
        # *.reflecttech.ai. The UA below is allowed through.
        resp = requests.post(
            INGEST_ENDPOINT,
            json=event,
            headers={
                "Authorization": f"Bearer {token}",
                "User-Agent": "read-mirror-daemon/1.0 (reflection-substrate)",
            },
            timeout=5,
        )
        if 200 <= resp.status_code < 300:
            return ("shipped", None)
        return ("local", f"http_{resp.status_code}")
    except Exception as e:  # noqa: BLE001
        return ("local", f"exc_{type(e).__name__}")


def append_local(event: dict, reason: Optional[str]) -> None:
    LOCAL_EVENTS.parent.mkdir(parents=True, exist_ok=True)
    record = dict(event)
    if reason is not None:
        record["_local_reason"] = reason
    with LOCAL_EVENTS.open("a") as f:
        f.write(json.dumps(record) + "\n")


def discover_tracks() -> list[dict]:
    """Scan every linked project's ``agent/runtime/tracks/*/`` for
    canonical track names + state.

    Each subdir is a track. ``originator`` is the human inbox surface
    (``human.flag``) and is intentionally excluded from the sync — it is
    not a wake-driven track in the dashboard's data model.

    State derivation: a ``manual.flag`` file at the track root marks
    the track as disabled (only fires on explicit ``reflect wake start``);
    absence means enabled (auto-fires on inbox signal + cron). We
    don't read full track manifests here — the dashboard cares about
    the existence + binary enabled/disabled bit. Richer fields ship
    in a later sync.

    Cross-project aggregation (Phase 2,
    design.per-project-agent-ownership~e130546a §4.3): walks every
    linked project root via :func:`each_linked_project_root` so tracks
    living under linked projects (e.g. ``tbd/agent/runtime/tracks/
    crimes-drafter/``) show up in the dashboard too.
    """
    from agent.runtime.lib.linked_projects import (  # noqa: PLC0415
        each_linked_project_root,
    )
    tracks: list[dict] = []
    seen: set[str] = set()
    for proj_root in each_linked_project_root(REPO_ROOT):
        tracks_dir = proj_root / "agent" / "runtime" / "tracks"
        if not tracks_dir.exists():
            continue
        for entry in sorted(tracks_dir.iterdir()):
            if not entry.is_dir() or entry.is_symlink():
                continue
            name = entry.name
            if name.startswith("."):
                continue
            if name in seen:
                # Same track name appearing under two project roots:
                # keep the orchestrator's entry (yielded first) and
                # skip duplicates from linked projects.
                continue
            seen.add(name)
            # The originator inbox is not a wake-driven track.
            if (entry / "human.flag").exists():
                continue
            state = (
                "disabled" if (entry / "manual.flag").exists() else "enabled"
            )
            tracks.append({"name": name, "state": state})
    return tracks


def push_tracks_sync(
    tracks: list[dict], token: Optional[str]
) -> tuple[str, Optional[str]]:
    """POST the canonical track snapshot to the dashboard.

    Return ("shipped", None) on 2xx, ("skipped", reason) otherwise.
    """
    if not token or requests is None:
        return ("skipped", "no_token" if not token else "no_requests")
    body = {
        "instance_id": INSTANCE_ID,
        "at": int(time.time()),
        "tracks": tracks,
    }
    try:
        resp = requests.post(
            TRACKS_SYNC_ENDPOINT,
            json=body,
            headers={
                "Authorization": f"Bearer {token}",
                "User-Agent": "read-mirror-daemon/1.0 (reflection-substrate)",
            },
            timeout=10,
        )
        if 200 <= resp.status_code < 300:
            return ("shipped", None)
        return ("skipped", f"http_{resp.status_code}")
    except Exception as e:  # noqa: BLE001
        return ("skipped", f"exc_{type(e).__name__}")


def _parse_decided_at(value) -> Optional[int]:
    """Coerce a YAML/JSON decided_at to unix seconds.

    Accepts ISO 8601 (with either ``:`` or ``-`` time separator and
    optional ``Z``), unix-int, or datetime-shaped values that
    PyYAML auto-parses. Returns None when unparseable.
    """
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return int(value)
    if hasattr(value, "timestamp"):  # datetime / date
        try:
            return int(value.timestamp())
        except Exception:  # noqa: BLE001
            return None
    if not isinstance(value, str):
        return None
    s = value.strip()
    if not s:
        return None
    try:
        return _iso_to_unix(s)
    except Exception:  # noqa: BLE001
        return None


def discover_decisions() -> list[dict]:
    """Walk every track's state/decisions.{yaml,jsonl} pair.

    Returns one entry per decisions.jsonl line for the track,
    flagged ``active: true`` iff the decision_id is also present
    in the (live) decisions.yaml snapshot. When jsonl is absent
    but yaml exists, yaml entries become the source of truth and
    are all flagged active.
    """
    from agent.runtime.lib.linked_projects import (  # noqa: PLC0415
        each_linked_project_root,
    )
    out: list[dict] = []
    if yaml is None:
        return out
    seen_tracks: set[str] = set()
    track_dirs: list[Path] = []
    for proj_root in each_linked_project_root(REPO_ROOT):
        tracks_dir = proj_root / "agent" / "runtime" / "tracks"
        if not tracks_dir.exists():
            continue
        for entry in sorted(tracks_dir.iterdir()):
            if not entry.is_dir() or entry.is_symlink() or entry.name.startswith("."):
                continue
            if entry.name in seen_tracks:
                continue
            seen_tracks.add(entry.name)
            track_dirs.append(entry)
    for track_dir in track_dirs:
        name = track_dir.name
        state_dir = track_dir / "state"
        yaml_path = state_dir / "decisions.yaml"
        jsonl_path = state_dir / "decisions.jsonl"
        if not yaml_path.exists() and not jsonl_path.exists():
            continue

        # Active id set: ids currently in decisions.yaml.
        active_ids: set[str] = set()
        yaml_entries: dict[str, dict] = {}
        if yaml_path.exists():
            try:
                raw = yaml.safe_load(yaml_path.read_text()) or []
            except Exception:  # noqa: BLE001
                raw = []
            if isinstance(raw, list):
                for entry in raw:
                    if not isinstance(entry, dict):
                        continue
                    did = entry.get("id")
                    if not isinstance(did, str) or not did:
                        continue
                    active_ids.add(did)
                    yaml_entries[did] = entry

        # Full history: prefer jsonl when present; else fall back to
        # the yaml snapshot (no superseded history).
        seen: set[str] = set()
        if jsonl_path.exists():
            try:
                for raw_line in jsonl_path.read_text().splitlines():
                    raw_line = raw_line.strip()
                    if not raw_line:
                        continue
                    try:
                        entry = json.loads(raw_line)
                    except Exception:  # noqa: BLE001
                        continue
                    did = entry.get("id")
                    if not isinstance(did, str) or not did:
                        continue
                    decided_at = _parse_decided_at(entry.get("decided_at"))
                    if decided_at is None:
                        continue
                    summary = entry.get("summary") or ""
                    if not isinstance(summary, str):
                        summary = str(summary)
                    rationale = entry.get("rationale")
                    if rationale is not None and not isinstance(rationale, str):
                        rationale = str(rationale)
                    supersedes = entry.get("supersedes")
                    if supersedes is not None and not isinstance(
                        supersedes, str
                    ):
                        supersedes = None
                    out.append(
                        {
                            "track": name,
                            "decision_id": did,
                            "summary": summary,
                            "rationale": rationale,
                            "decided_at": decided_at,
                            "supersedes": supersedes,
                            "active": did in active_ids,
                        }
                    )
                    seen.add(did)
            except OSError:
                pass

        # Append any yaml-only ids the jsonl didn't cover (typical when
        # a track ships yaml without a paired jsonl).
        for did, entry in yaml_entries.items():
            if did in seen:
                continue
            decided_at = _parse_decided_at(entry.get("decided_at"))
            if decided_at is None:
                continue
            summary = entry.get("summary") or ""
            if not isinstance(summary, str):
                summary = str(summary)
            rationale = entry.get("rationale")
            if rationale is not None and not isinstance(rationale, str):
                rationale = str(rationale)
            supersedes = entry.get("supersedes")
            if supersedes is not None and not isinstance(supersedes, str):
                supersedes = None
            out.append(
                {
                    "track": name,
                    "decision_id": did,
                    "summary": summary,
                    "rationale": rationale,
                    "decided_at": decided_at,
                    "supersedes": supersedes,
                    "active": True,
                }
            )
    return out


def push_decisions_sync(
    decisions: list[dict], token: Optional[str]
) -> tuple[str, Optional[str]]:
    """POST the canonical decision-log snapshot.

    Mirrors ``push_tracks_sync`` — same auth, same UA, same
    error-vs-skip semantics.
    """
    if not token or requests is None:
        return ("skipped", "no_token" if not token else "no_requests")
    body = {
        "instance_id": INSTANCE_ID,
        "at": int(time.time()),
        "decisions": decisions,
    }
    try:
        resp = requests.post(
            DECISIONS_SYNC_ENDPOINT,
            json=body,
            headers={
                "Authorization": f"Bearer {token}",
                "User-Agent": "read-mirror-daemon/1.0 (reflection-substrate)",
            },
            timeout=15,
        )
        if 200 <= resp.status_code < 300:
            return ("shipped", None)
        return ("skipped", f"http_{resp.status_code}")
    except Exception as e:  # noqa: BLE001
        return ("skipped", f"exc_{type(e).__name__}")


# ----------------------------------------------------------------------
# Deliverable events
# ----------------------------------------------------------------------


def _load_deliverables_state() -> dict:
    """Return {deliverable_id: {"hash": str, "lifecycle": str}}."""
    if not DELIVERABLES_STATE_FILE.exists() or yaml is None:
        return {}
    try:
        data = yaml.safe_load(DELIVERABLES_STATE_FILE.read_text()) or {}
    except Exception:  # noqa: BLE001
        return {}
    if not isinstance(data, dict):
        return {}
    out: dict = {}
    for k, v in data.items():
        if isinstance(v, dict):
            out[str(k)] = {
                "hash": str(v.get("hash", "")),
                "lifecycle": str(v.get("lifecycle", "")),
            }
    return out


def _save_deliverables_state(state: dict) -> None:
    DELIVERABLES_STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Cursor for read_mirror_daemon deliverable diff. Managed automatically.",
    ]
    for did in sorted(state.keys()):
        entry = state[did]
        h = entry.get("hash", "")
        lc = entry.get("lifecycle", "")
        lines.append(f"{did}:")
        lines.append(f"  hash: {h}")
        lines.append(f"  lifecycle: {lc}")
    tmp = DELIVERABLES_STATE_FILE.with_suffix(
        DELIVERABLES_STATE_FILE.suffix + ".tmp"
    )
    tmp.write_text("\n".join(lines) + "\n")
    tmp.replace(DELIVERABLES_STATE_FILE)


def _parse_deliverable_marker(path: Path) -> Optional[dict]:
    """Extract the @scry.entry YAML block from a deliverable .md file.

    Returns the parsed dict or None if no marker / parse fails.
    """
    if yaml is None:
        return None
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    start = text.find("@scry.entry")
    if start == -1:
        return None
    # Marker is in an HTML comment: <!-- @scry.entry ... @scry.entry.end -->
    end = text.find("@scry.entry.end", start)
    if end == -1:
        return None
    block = text[start + len("@scry.entry"): end]
    # Strip leading newline; the body is YAML until the end marker.
    try:
        data = yaml.safe_load(block)
    except Exception:  # noqa: BLE001
        return None
    if not isinstance(data, dict):
        return None
    return data


def _deliverable_event(
    marker: dict, kind: str, at: int, body_path: str
) -> Optional[dict]:
    """Build a deliverable.* event payload from a parsed marker."""
    did = marker.get("id")
    if not isinstance(did, str) or not did:
        return None
    extras = marker.get("extras") if isinstance(marker.get("extras"), dict) else {}
    track = extras.get("track") if extras else None
    if not isinstance(track, str) or not track:
        # Tags may carry scope:<track>
        track = "unknown"
        for tag in marker.get("tags") or []:
            if isinstance(tag, str) and tag.startswith("scope:"):
                track = tag.split(":", 1)[1]
                break
    payload = {
        "deliverable_id": did,
        "summary": marker.get("summary") or "",
        "status": marker.get("status") or "",
        "lifecycle": extras.get("lifecycle") if extras else None,
        "opened_at": extras.get("opened_at") if extras else None,
        "closed_at": extras.get("closed_at") if extras else None,
        "closed_by": extras.get("closed_by") if extras else None,
        "closure_reason": extras.get("closure_reason") if extras else None,
        "symptom_key": extras.get("symptom_key") if extras else None,
        "marker_path": body_path,
        "schema_version": SCHEMA_VERSION,
    }
    # Coerce non-string scalars (PyYAML auto-parses dates) for D1.
    for k, v in list(payload.items()):
        if v is not None and not isinstance(v, (str, int, float, bool, dict, list)):
            payload[k] = str(v)
    return {
        "instance_id": INSTANCE_ID,
        "at": at,
        "kind": kind,
        "track": track,
        "payload": payload,
    }


def scan_deliverables(token: Optional[str]) -> dict:
    """Diff deliverable markers against cursor, emit + ship events.

    Returns a stats dict for logging.
    """
    import hashlib

    stats = {"minted": 0, "transitioned": 0, "closed": 0, "abandoned": 0, "skipped": 0}
    if not DELIVERABLES_DIR.exists():
        return stats
    prev = _load_deliverables_state()
    new_state: dict = {}
    now = int(time.time())
    for p in sorted(DELIVERABLES_DIR.glob("*.md")):
        marker = _parse_deliverable_marker(p)
        if not marker:
            continue
        did = marker.get("id")
        if not isinstance(did, str) or not did:
            continue
        extras = marker.get("extras") if isinstance(marker.get("extras"), dict) else {}
        lifecycle = (extras or {}).get("lifecycle") or marker.get("status") or ""
        if not isinstance(lifecycle, str):
            lifecycle = str(lifecycle)
        try:
            raw = p.read_bytes()
        except OSError:
            continue
        h = hashlib.sha256(raw).hexdigest()
        prior = prev.get(did)
        rel_path = str(p.relative_to(REPO_ROOT)) if p.is_absolute() else str(p)
        events: list[tuple[str, str]] = []  # (kind, lifecycle)
        if prior is None:
            events.append(("deliverable.minted", lifecycle))
        elif prior.get("hash") != h:
            prior_lc = prior.get("lifecycle", "")
            if prior_lc != lifecycle:
                if lifecycle == "closed":
                    events.append(("deliverable.closed", lifecycle))
                elif lifecycle == "abandoned":
                    events.append(("deliverable.abandoned", lifecycle))
                else:
                    events.append(("deliverable.transitioned", lifecycle))
            else:
                events.append(("deliverable.transitioned", lifecycle))

        for kind, _lc in events:
            evt = _deliverable_event(marker, kind, now, rel_path)
            if evt is None:
                stats["skipped"] += 1
                continue
            outcome, reason = ship_event(evt, token)
            if outcome == "shipped":
                if kind == "deliverable.minted":
                    stats["minted"] += 1
                elif kind == "deliverable.closed":
                    stats["closed"] += 1
                elif kind == "deliverable.abandoned":
                    stats["abandoned"] += 1
                else:
                    stats["transitioned"] += 1
            else:
                append_local(evt, reason)
        new_state[did] = {"hash": h, "lifecycle": lifecycle}

    # Preserve cursor for deliverables that were renamed/removed from
    # disk — they're not actionable but we don't want to re-mint if
    # the file reappears with a stale-hash interpretation. Merge.
    for did, prior in prev.items():
        if did not in new_state:
            new_state[did] = prior

    _save_deliverables_state(new_state)
    return stats


def tick(state: dict, token: Optional[str]) -> dict:
    """Read any new bytes from the heartbeat log and ship/log per line."""
    if not HEARTBEAT_LOG.exists():
        return state
    size = HEARTBEAT_LOG.stat().st_size
    offset = int(state.get("last_offset", 0))
    if offset > size:
        # Log was rotated or truncated; restart from the top.
        offset = 0
    if offset == size:
        return state
    with HEARTBEAT_LOG.open("rb") as f:
        f.seek(offset)
        chunk = f.read(size - offset).decode("utf-8", errors="replace")
    # Only act on whole lines; preserve the final partial-line bytes for
    # the next tick.
    lines = chunk.split("\n")
    consumed = 0
    for ln in lines[:-1]:
        evt = parse_heartbeat_line(ln)
        consumed += len(ln) + 1  # +1 for the newline we split on
        if evt is None:
            continue
        outcome, reason = ship_event(evt, token)
        if outcome == "shipped":
            state["shipped_count"] = int(state.get("shipped_count", 0)) + 1
        else:
            append_local(evt, reason)
            state["local_count"] = int(state.get("local_count", 0)) + 1
    state["last_offset"] = offset + consumed
    save_state(state)
    return state


def _parse_inbox_event_line(line: str) -> Optional[dict]:
    """Translate a substrate events.jsonl line into the canonical
    {instance_id, at, kind, track, payload} shape expected by
    /api/events/ingest. Returns None for non-inbox kinds, malformed
    lines, or events with unparseable timestamps.
    """
    line = line.strip()
    if not line:
        return None
    try:
        raw = json.loads(line)
    except json.JSONDecodeError:
        return None
    kind = raw.get("type")
    if kind not in INBOX_EVENT_KINDS:
        return None
    at_iso = raw.get("at")
    if not isinstance(at_iso, str):
        return None
    try:
        at_unix = _iso_to_unix(at_iso)
    except Exception:  # noqa: BLE001
        return None
    track = raw.get("track")
    payload = raw.get("payload") or {}
    return {
        "instance_id": INSTANCE_ID,
        "at": at_unix,
        "kind": kind,
        "track": track if isinstance(track, str) else None,
        "payload": payload if isinstance(payload, dict) else {},
    }


def _today_events_path() -> Path:
    """The events jsonl file for today (UTC)."""
    today = time.strftime("%Y-%m-%d", time.gmtime())
    return EVENTS_DIR / f"{today}.jsonl"


def tick_inbox_events(state: dict, token: Optional[str]) -> dict:
    """Tail today's substrate events jsonl and ship inbox.delivered /
    inbox.consumed events. Tracks cursor as {filename, offset} so day
    rollover resets to offset 0 on the new file.
    """
    path = _today_events_path()
    if not path.exists():
        return state
    cursor = state.get("inbox_events", {}) or {}
    last_name = cursor.get("filename")
    last_offset = int(cursor.get("offset", 0))
    if last_name != path.name:
        # Day rolled over (or first run). Start at end of NEW file —
        # historical events stay in their old jsonl and were never
        # shipped; we only forward going-forward to avoid backfilling
        # weeks of inbox traffic on first deploy.
        last_offset = path.stat().st_size
        last_name = path.name
    size = path.stat().st_size
    if last_offset > size:
        last_offset = 0
    if last_offset == size:
        state["inbox_events"] = {"filename": last_name, "offset": last_offset}
        save_state(state)
        return state
    with path.open("rb") as f:
        f.seek(last_offset)
        chunk = f.read(size - last_offset).decode("utf-8", errors="replace")
    lines = chunk.split("\n")
    consumed = 0
    for ln in lines[:-1]:
        consumed += len(ln) + 1
        evt = _parse_inbox_event_line(ln)
        if evt is None:
            continue
        outcome, reason = ship_event(evt, token)
        if outcome == "shipped":
            state["shipped_count"] = int(state.get("shipped_count", 0)) + 1
        else:
            append_local(evt, reason)
            state["local_count"] = int(state.get("local_count", 0)) + 1
    state["inbox_events"] = {
        "filename": last_name,
        "offset": last_offset + consumed,
    }
    save_state(state)
    return state


def _load_token() -> Optional[str]:
    """Source the ingest bearer token. Env wins; falls back to
    agent/secrets/read-mirror-bearer.txt so the daemon works under
    plain systemd / cron without an explicit Environment= directive.
    """
    env = os.environ.get("REFLECT_READ_MIRROR_TOKEN")
    if env:
        return env
    secret = REPO_ROOT / "agent/secrets/read-mirror-bearer.txt"
    if secret.exists():
        return secret.read_text().strip() or None
    return None


def run() -> int:
    token = _load_token()
    state = load_state()
    last_tracks_sync = 0.0
    last_decisions_sync = 0.0
    last_deliverables_scan = 0.0
    while True:
        try:
            state = tick(state, token)
        except Exception as e:  # noqa: BLE001
            sys.stderr.write(f"[read-mirror] tick error: {e}\n")
        try:
            state = tick_inbox_events(state, token)
        except Exception as e:  # noqa: BLE001
            sys.stderr.write(f"[read-mirror] inbox-events tick error: {e}\n")
        now = time.monotonic()
        if now - last_tracks_sync >= TRACKS_SYNC_INTERVAL_S:
            try:
                outcome, reason = push_tracks_sync(discover_tracks(), token)
                if outcome != "shipped":
                    sys.stderr.write(
                        f"[read-mirror] tracks-sync skipped: {reason}\n"
                    )
            except Exception as e:  # noqa: BLE001
                sys.stderr.write(f"[read-mirror] tracks-sync error: {e}\n")
            last_tracks_sync = now
        if now - last_decisions_sync >= DECISIONS_SYNC_INTERVAL_S:
            try:
                decisions = discover_decisions()
                outcome, reason = push_decisions_sync(decisions, token)
                if outcome != "shipped":
                    sys.stderr.write(
                        f"[read-mirror] decisions-sync skipped: {reason}"
                        f" (count={len(decisions)})\n"
                    )
            except Exception as e:  # noqa: BLE001
                sys.stderr.write(f"[read-mirror] decisions-sync error: {e}\n")
            last_decisions_sync = now
        if now - last_deliverables_scan >= DELIVERABLES_SCAN_INTERVAL_S:
            try:
                stats = scan_deliverables(token)
                if any(stats.values()):
                    sys.stderr.write(
                        f"[read-mirror] deliverables scan: {stats}\n"
                    )
            except Exception as e:  # noqa: BLE001
                sys.stderr.write(f"[read-mirror] deliverables-scan error: {e}\n")
            last_deliverables_scan = now
        time.sleep(POLL_INTERVAL_S)


def run_once() -> int:
    """Single-tick mode for tests / manual verification."""
    token = _load_token()
    state = load_state()
    state = tick(state, token)
    print(
        json.dumps(
            {
                "last_offset": state.get("last_offset"),
                "shipped_count": state.get("shipped_count"),
                "local_count": state.get("local_count"),
            }
        )
    )
    return 0


def run_sync_tracks_once() -> int:
    """Push the canonical track snapshot to the dashboard, then exit.

    Used to seed `tracks_canonical` on prod the first time and to
    re-sync on demand from outside the long-running daemon.
    """
    token = _load_token()
    tracks = discover_tracks()
    outcome, reason = push_tracks_sync(tracks, token)
    print(
        json.dumps(
            {
                "outcome": outcome,
                "reason": reason,
                "track_count": len(tracks),
                "endpoint": TRACKS_SYNC_ENDPOINT,
                "instance_id": INSTANCE_ID,
            }
        )
    )
    return 0 if outcome == "shipped" else 1


def run_sync_decisions_once() -> int:
    """Push the canonical decision-log snapshot to the dashboard, then exit."""
    token = _load_token()
    decisions = discover_decisions()
    outcome, reason = push_decisions_sync(decisions, token)
    print(
        json.dumps(
            {
                "outcome": outcome,
                "reason": reason,
                "decision_count": len(decisions),
                "endpoint": DECISIONS_SYNC_ENDPOINT,
                "instance_id": INSTANCE_ID,
            }
        )
    )
    return 0 if outcome == "shipped" else 1


def run_scan_deliverables_once() -> int:
    """Scan deliverable markers + ship event diff, then exit."""
    token = _load_token()
    stats = scan_deliverables(token)
    print(
        json.dumps(
            {
                "stats": stats,
                "endpoint": INGEST_ENDPOINT,
                "instance_id": INSTANCE_ID,
            }
        )
    )
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--once":
        sys.exit(run_once())
    if len(sys.argv) > 1 and sys.argv[1] == "--sync-tracks-once":
        sys.exit(run_sync_tracks_once())
    if len(sys.argv) > 1 and sys.argv[1] == "--sync-decisions-once":
        sys.exit(run_sync_decisions_once())
    if len(sys.argv) > 1 and sys.argv[1] == "--scan-deliverables-once":
        sys.exit(run_scan_deliverables_once())
    sys.exit(run())
