# @scry.bind impl.hp_generator~e1f7aeba spec.health-probe-generator~1f7aeba2#FR3,FR4,FR5,FR7
# @scry.bind impl.hp_generator-invariants~e1f7aeba spec.health-probe-generator~1f7aeba2#INV-1,INV-2,INV-3,INV-5
"""Module — S3gp generator phase (health-probe-generator).

Implements `spec.health-probe-generator~1f7aeba2`:

  FR3   — Generator phase iteration (after both S2gp phases per DR2).
  FR4   — Duplicate suppression by (symptom_key, track).
  FR5   — Deliverable open: render Jinja2 templates, mint id, persist
          marker with extras.acceptance + extras.symptom_key +
          extras.generated_by + extras.symptom_observation.
  FR7   — Heartbeat-log instrumentation (hp-opened / hp-suppress-duplicate
          / hp-skip-disabled / hp-symptom-not-firing / hp-observation-deferred).
  INV-1 — Duplicate suppression is absolute (pre-write index check).
  INV-2 — Generator phase emits no fire signals (returns None / void).
  INV-3 — Generator phase runs after both S2gp phases (wired in tick.py).
  INV-5 — Disabled tracks receive zero generations.
  DR3   — One deliverable per (symptom-key, track).
  DR4   — Generated deliverables carry explicit provenance.
  DR5   — Generated probe is the inverse of the symptom.
  DR6   — Disabled-track non-generation.

The catalog itself is loaded via `agent.lib.symptom_catalog`; this
module is the runtime arm that iterates entries and opens deliverables.
INV-2 is structurally enforced: this module returns None and never
touches the dispatcher's fire/skip decision path.

Per-track scoping. The generator phase is invoked from each per-track
tick.py invocation (Step 4, after S2gp probe + bolt-on). It iterates
ONLY the catalog entries whose owning_track matches the current track.
The duplicate-suppression check guards against any race between
parallel ticks observing the same symptom.

Public surface:
  hp_generator_phase(track, catalog, root, now)  — the tick-layer entry.
  observe_symptom(entry, state, now)             — pure observation eval.
  open_deliverable(entry, observation, root, now) — FR5 deliverable open.
  HP_HEARTBEAT_KINDS                              — the FR7 enum.
"""
from __future__ import annotations

import logging
import os
import re
import secrets
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from agent.lib.scry_path import resolve_heartbeat_log

import yaml

from agent.lib.symptom_catalog import (
    Catalog,
    CatalogLoadError,
    DEFAULT_TICK_BUDGET_SECONDS,
    SymptomEntry,
    load_catalog,
    reload_if_changed,
)
from agent.lib.roots import policy_file

logger = logging.getLogger(__name__)


# ------------------------------------------------------------------
# Constants
# ------------------------------------------------------------------

HP_HEARTBEAT_KINDS = (
    "hp-opened",
    "hp-suppress-duplicate",
    "hp-skip-disabled",
    "hp-symptom-not-firing",
    "hp-observation-deferred",
)

# FR4 / DR3: lifecycle states that count as "active" for dup-suppression.
# Includes "blocked-on-trigger" forward-compatibly; the S1gp / cwt rev-5
# work will add the state to a_marker.LIFECYCLE_STATES. Until then,
# the set difference is silently empty.
ACTIVE_LIFECYCLE_STATES = frozenset(
    {"draft", "active", "blocked-on-trigger"}
)

# Path to the substrate-level catalog file.
CATALOG_REL_PATH = Path("agent/runtime/symptom-catalog.yaml")

# Heartbeat log path is resolved via resolve_heartbeat_log() from
# agent/lib/scry_path.py at call time (supports both .scry/ and legacy
# agent/drivers/@local/scry/ layouts).

# Per-symptom observation state lives next to the catalog.
OBSERVATION_STATE_REL = Path("agent/runtime/symptom_observations.yaml")

# hp-symptom-not-firing rate-limit window (FR7: at most once per
# (symptom_key, hour)).
NOT_FIRING_RATE_LIMIT_SECONDS = 3600

# FR5: raw-signal fingerprint truncation cap (per DR4).
SIGNAL_FINGERPRINT_MAX_CHARS = 1024


# ------------------------------------------------------------------
# Lazy imports for runtime-only deps
# ------------------------------------------------------------------


def _import_jinja2_env():
    """Return a Jinja2 Environment (sandboxed; substitution-friendly)."""
    from jinja2 import Environment, StrictUndefined

    return Environment(undefined=StrictUndefined, autoescape=False)


def _import_marker_module():
    """Return the agent.runtime.deliverable.a_marker module."""
    from agent.runtime.deliverable import a_marker

    return a_marker


def _import_open_scoped():
    """Return open_scoped from agent.runtime.deliverable.i_cli."""
    from agent.runtime.deliverable.i_cli import open_scoped

    return open_scoped


# ------------------------------------------------------------------
# Observation state — minimal rolling window per symptom_key
# ------------------------------------------------------------------


@dataclass
class _ObservationWindow:
    """In-memory rolling window for a single symptom_key."""

    last_observed_at: float = 0.0
    statuses: list[int] = field(default_factory=list)  # rolling list of HTTP statuses


def _load_observation_state(path: Path) -> dict[str, _ObservationWindow]:
    """Load the persisted observation state, or return empty dict."""
    if not path.exists():
        return {}
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except (yaml.YAMLError, OSError) as e:
        logger.warning("[hp] cannot read observation state %s: %s", path, e)
        return {}
    out: dict[str, _ObservationWindow] = {}
    for sk, entry in (raw.get("symptoms") or {}).items():
        if not isinstance(entry, dict):
            continue
        out[sk] = _ObservationWindow(
            last_observed_at=float(entry.get("last_observed_at", 0.0)),
            statuses=list(entry.get("statuses", []))[-32:],  # cap depth
        )
    return out


def _save_observation_state(
    path: Path, state: dict[str, _ObservationWindow]
) -> None:
    """Atomic write of observation state."""
    payload = {
        "symptoms": {
            sk: {
                "last_observed_at": w.last_observed_at,
                "statuses": list(w.statuses)[-32:],
            }
            for sk, w in state.items()
        }
    }
    tmp = path.with_suffix(path.suffix + ".tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp.write_text(
            yaml.safe_dump(payload, sort_keys=True, default_flow_style=False),
            encoding="utf-8",
        )
        os.replace(str(tmp), str(path))
    except OSError as e:
        logger.warning("[hp] cannot write observation state %s: %s", path, e)
        try:
            tmp.unlink(missing_ok=True)
        except Exception:
            pass


# ------------------------------------------------------------------
# Observation evaluation
# ------------------------------------------------------------------


@dataclass
class ObservationResult:
    """Output of observe_symptom: did the symptom fire this tick?

    Carries the raw observation record (placed under
    extras.symptom_observation on the opened deliverable per DR4)."""

    firing: bool
    record: dict[str, Any] = field(default_factory=dict)
    fingerprint: str = ""  # truncated raw signal per FR5


def _poll_http_status(
    endpoint: str, *, timeout_seconds: float = 5.0
) -> tuple[int, str]:
    """Make a single GET and return (status_code, body_snippet).

    Network failures map to status_code=0. body_snippet is truncated.
    Used by the http-status observation kind only. We intentionally use
    httpx (the dep is already in pyproject) rather than requests so the
    behavior is consistent with the rest of the substrate.
    """
    try:
        import httpx
    except ImportError:  # pragma: no cover — httpx is a hard dep
        return (0, "httpx not installed")
    try:
        resp = httpx.get(endpoint, timeout=timeout_seconds, follow_redirects=False)
        body = resp.text
    except Exception as e:
        return (0, f"request failed: {e}")
    return (resp.status_code, body[:512])


def observe_symptom(
    entry: SymptomEntry,
    *,
    state: dict[str, _ObservationWindow],
    now: float,
    http_poller=_poll_http_status,
    log_reader=None,
) -> ObservationResult:
    """Evaluate one catalog entry's observation against the rolling state.

    Pure function modulo the injected `http_poller` / `log_reader` callables
    (tests can inject deterministic doubles). Mutates `state[entry.symptom_key]`
    in-place to record the observation.
    """
    kind = entry.observation["kind"]
    win = state.setdefault(entry.symptom_key, _ObservationWindow())
    win.last_observed_at = now

    if kind == "http-status":
        endpoint = entry.observation["endpoint"]
        threshold = int(entry.observation["consecutive_bad_threshold"])
        bad_classes = set(entry.observation["bad_status_classes"])

        status, body = http_poller(endpoint)
        win.statuses.append(status)
        win.statuses = win.statuses[-max(threshold, 8) :]

        def _is_bad(code: int) -> bool:
            if code == 0:
                return True  # network failure counts as bad
            return (code // 100) in bad_classes

        firing = len(win.statuses) >= threshold and all(
            _is_bad(c) for c in win.statuses[-threshold:]
        )
        record = {
            "observation_kind": "http-status",
            "endpoint": endpoint,
            "bad_status_classes": sorted(bad_classes),
            "consecutive_bad_threshold": threshold,
            "recent_statuses": list(win.statuses[-threshold:]),
            "observed_at": _iso_now(now),
        }
        fp = (
            f"HTTP {status} from {endpoint}\n"
            f"recent: {win.statuses[-threshold:]}\n"
            f"body[:512]: {body}"
        )[:SIGNAL_FINGERPRINT_MAX_CHARS]
        return ObservationResult(firing=firing, record=record, fingerprint=fp)

    if kind == "log-pattern":
        log_source = entry.observation["log_source"]
        pattern = entry.observation["pattern"]
        threshold = int(entry.observation["match_threshold"])
        window_s = int(entry.observation["window_seconds"])

        # Pluggable reader for tests; default reads the file directly.
        if log_reader is None:
            try:
                p = Path(log_source)
                if not p.exists():
                    raw = ""
                else:
                    raw = p.read_text(encoding="utf-8", errors="replace")
            except OSError:
                raw = ""
        else:
            raw = log_reader(log_source, window_s, now)

        try:
            matches = re.findall(pattern, raw)
        except re.error:
            matches = []
        match_count = len(matches)
        firing = match_count >= threshold
        record = {
            "observation_kind": "log-pattern",
            "log_source": log_source,
            "pattern": pattern,
            "match_threshold": threshold,
            "window_seconds": window_s,
            "match_count": match_count,
            "observed_at": _iso_now(now),
        }
        sample = "\n".join(str(m) for m in matches[:10])
        fp = (
            f"log {log_source} pattern={pattern!r}\n"
            f"matches={match_count} (threshold={threshold})\n"
            f"sample:\n{sample}"
        )[:SIGNAL_FINGERPRINT_MAX_CHARS]
        return ObservationResult(firing=firing, record=record, fingerprint=fp)

    # Unknown kind — should be caught at catalog-load; treat as not firing.
    return ObservationResult(firing=False, record={"observation_kind": kind})


# ------------------------------------------------------------------
# Duplicate suppression (FR4 / INV-1 / DR3)
# ------------------------------------------------------------------


def find_active_deliverable_for(
    symptom_key: str,
    track: str,
    *,
    root: Path,
) -> Optional[str]:
    """Return the deliverable id of an active scoped deliverable matching
    (extras.symptom_key == symptom_key, extras.track == track,
    extras.lifecycle in ACTIVE_LIFECYCLE_STATES), or None.

    Reads `agent/deliverables/*.md` directly; lightweight and avoids the
    full a_marker.load_marker overhead.
    """
    deliverable_dir = root / "agent" / "deliverables"
    if not deliverable_dir.is_dir():
        return None
    for f in sorted(deliverable_dir.glob("deliverable.*.md")):
        try:
            text = f.read_text(encoding="utf-8")
        except OSError:
            continue
        # Cheap pre-filter on string match — avoids YAML parsing every file.
        if symptom_key not in text or track not in text:
            continue
        marker = _parse_marker(text)
        if marker is None:
            continue
        extras = marker.get("extras") or {}
        if extras.get("shape") != "scoped":
            continue
        if extras.get("track") != track:
            continue
        if extras.get("symptom_key") != symptom_key:
            continue
        lc = extras.get("lifecycle")
        if lc in ACTIVE_LIFECYCLE_STATES:
            return marker.get("id")
    return None


def _parse_marker(text: str) -> Optional[dict[str, Any]]:
    """Extract the @scry.entry YAML block. Returns the parsed dict or None."""
    OPEN = "<!-- @scry.entry"
    CLOSE = "@scry.entry.end -->"
    i = text.find(OPEN)
    if i < 0:
        return None
    j = text.find(CLOSE, i)
    if j < 0:
        return None
    body = text[i + len(OPEN) : j]
    try:
        data = yaml.safe_load(body)
    except yaml.YAMLError:
        return None
    if not isinstance(data, dict):
        return None
    return data


# ------------------------------------------------------------------
# Deliverable open (FR5)
# ------------------------------------------------------------------


def _slugify_for_deliverable_id(raw: str) -> str:
    """Normalize a rendered slug to the `[a-z0-9-]+` shape required by
    spec.deliverable~5af0b171 FR2.

    Lowercase, drop characters outside [a-z0-9-], collapse runs of `-`,
    strip leading/trailing `-`. An empty result (degenerate template)
    becomes "gp-symptom" so the id is at least minimally well-formed.
    """
    s = raw.lower()
    s = re.sub(r"[^a-z0-9-]+", "-", s)
    s = re.sub(r"-+", "-", s).strip("-")
    return s or "gp-symptom"


def _runtime_mint_scoped(slug: str) -> str:
    """Mint a `deliverable.{slug}~{8hex}` id locally.

    Mirrors what `scry_mint_with_check` would produce; the scry watcher
    indexes the marker once it lands on disk. Random 8-hex collisions are
    astronomically unlikely; the dup-suppression check (FR4) catches any
    same-day same-(symptom_key, track) re-open before write.
    """
    return f"deliverable.{slug}~{secrets.token_hex(4)}"


def _render_template(template: str, context: dict[str, Any]) -> str:
    """Render a Jinja2 template against `context`. Raises on missing var
    (StrictUndefined) so a template bug is loud, not silent."""
    env = _import_jinja2_env()
    return env.from_string(template).render(**context)


def _iso_now(epoch: float | None = None) -> str:
    if epoch is None:
        epoch = time.time()
    return datetime.fromtimestamp(epoch, tz=timezone.utc).strftime(
        "%Y-%m-%dT%H-%M-%SZ"
    )


def _iso_week(epoch: float | None = None) -> str:
    if epoch is None:
        epoch = time.time()
    d = datetime.fromtimestamp(epoch, tz=timezone.utc)
    iso_year, iso_week, _ = d.isocalendar()
    return f"{iso_year}-W{iso_week:02d}"


def open_deliverable(
    entry: SymptomEntry,
    observation: ObservationResult,
    *,
    root: Path,
    now: float,
    id_minter=_runtime_mint_scoped,
) -> str:
    """FR5 deliverable open. Returns the persisted deliverable id.

    Renders the three Jinja2 templates against the FR1.deliverable_template
    template context (observation, iso_week, tick_at, symptom_key), mints
    the deliverable id, builds the extras dict with the acceptance block +
    provenance, and calls a_marker.save_marker.
    """
    context = {
        "observation": observation.record,
        "iso_week": _iso_week(now),
        "tick_at": _iso_now(now),
        "symptom_key": entry.symptom_key,
    }
    dt = entry.deliverable_template
    raw_slug = _render_template(dt["slug_template"], context)
    slug = _slugify_for_deliverable_id(raw_slug)
    summary = _render_template(dt["summary_template"], context)
    rationale = _render_template(dt["rationale_template"], context)
    deliverable_id = id_minter(slug)

    a_marker = _import_marker_module()
    a_marker.validate_id(deliverable_id, "scoped")

    # Flatten catalog probe_template.spec (dict — kind-shaped) to the S1gp
    # acceptance.probe.spec string shape per spec.acceptance-criteria FR1.
    probe_spec_dict = entry.probe_template["spec"]
    probe_kind = entry.probe_template["kind"]
    if probe_kind == "https":
        acceptance_probe_spec = probe_spec_dict["url"]
    elif probe_kind == "shell":
        acceptance_probe_spec = probe_spec_dict["cmd"]
    else:  # pragma: no cover — load_catalog rejects others
        acceptance_probe_spec = str(probe_spec_dict)
    acceptance = {
        "probe": {
            "kind": probe_kind,
            "spec": acceptance_probe_spec,
            "timeout_seconds": int(entry.probe_template.get("timeout_seconds", 10)),
        },
        "interval_seconds": int(entry.interval_seconds),
        "unmet_probe_counter": 0,
        "unmet_probe_threshold": int(entry.unmet_probe_threshold),
    }

    fingerprint = (observation.fingerprint or "")[:SIGNAL_FINGERPRINT_MAX_CHARS]
    extras: dict[str, Any] = {
        "shape": "scoped",
        "track": entry.owning_track,
        "lifecycle": "active",
        "opened_at": _iso_now(now),
        # S1gp / S3gp provenance
        "symptom_key": entry.symptom_key,
        "generated_by": "health-probe-generator",
        "symptom_observation": {
            "observed_at": observation.record.get("observed_at") or _iso_now(now),
            "source": entry.symptom_key,
            "raw_signal_fingerprint": fingerprint,
        },
        "acceptance": acceptance,
        # Estimates — generated deliverables carry placeholder estimates; the
        # owning track may revise. Per spec.deliverable~5af0b171 FR1, scoped
        # markers require these four fields.
        "estimate_cost_usd": 0.0,
        "estimate_wakes": 1,
        "estimate_wall_clock_hours": 0.0,
        "estimate_wake_time_hours": 0.0,
    }

    marker = a_marker.DeliverableMarker(
        id=deliverable_id,
        summary=summary,
        status="active",
        weight=float(dt["weight"]),
        tags=list(dt["tags"]),
        rationale=rationale,
        applies=(
            f"satisfying the acceptance probe for symptom "
            f"{entry.symptom_key}, observing the owning system's health"
        ),
        seeded_questions=[
            f"What is the acceptance probe for {entry.symptom_key}?",
            f"Why was a deliverable opened for {entry.symptom_key}?",
        ],
        extras=extras,
    )
    a_marker.save_marker(marker, minted=True)
    return deliverable_id


# ------------------------------------------------------------------
# Heartbeat-log emission (FR7)
# ------------------------------------------------------------------


def emit_heartbeat(
    log_path: Path,
    *,
    ts: float,
    track: str,
    kind: str,
    detail: str,
) -> bool:
    """Append a tab-separated heartbeat line. Matches the format used by
    `dp_emit_skip_line`. Returns True on success, False on I/O failure
    (logged, never raised — instrumentation must not stall the dispatcher)."""
    if kind not in HP_HEARTBEAT_KINDS:
        logger.warning("[hp] unknown heartbeat kind %r — emitting anyway", kind)
    iso = _iso_now(ts)
    line = f"{iso}\t{track}\t{kind}\t{detail}\n"
    try:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(line)
        return True
    except OSError as e:
        logger.warning("[hp] heartbeat append failed for %s: %s", log_path, e)
        return False


# ------------------------------------------------------------------
# Generator phase entry (INV-2: returns None)
# ------------------------------------------------------------------


@dataclass
class GeneratorPhaseResult:
    """Tick-local accumulation of generator-phase outcomes (testing aid;
    NOT a dispatch signal — INV-2 forbids that). Each entry is a tuple
    of (symptom_key, outcome, detail)."""

    opened: list[tuple[str, str]] = field(default_factory=list)
    suppressed: list[tuple[str, str]] = field(default_factory=list)
    skipped_disabled: list[str] = field(default_factory=list)
    not_firing: list[str] = field(default_factory=list)
    deferred: list[str] = field(default_factory=list)


def hp_generator_phase(
    track: str,
    catalog: Catalog,
    *,
    root: Path,
    now: float | None = None,
    tick_budget_seconds: float = DEFAULT_TICK_BUDGET_SECONDS,
    http_poller=_poll_http_status,
    log_reader=None,
    is_track_disabled=None,
) -> GeneratorPhaseResult:
    """FR3 generator phase. Iterates catalog entries owned by `track`.

    Per FR3:
      1. Iterate entries with owning_track == track.
      2. Per entry: observe, check duplicate, check disabled, open.
      3. Honor the per-tick budget cap.

    INV-2 invariant: this function returns a GeneratorPhaseResult (used by
    tests/observability), never a dispatch signal. The caller in
    `agent.lib.tick` discards the return value for production flow.

    INV-5 invariant: disabled tracks receive zero generations.
    """
    if now is None:
        now = time.time()

    result = GeneratorPhaseResult()
    log_path = resolve_heartbeat_log(root)
    state_path = root / OBSERVATION_STATE_REL
    state = _load_observation_state(state_path)

    # Default disabled-check: manual.flag presence at the track dir level.
    if is_track_disabled is None:
        from agent.runtime.track_flags import is_manual as _is_manual

        def is_track_disabled(t: str) -> bool:
            tdir = root / "agent" / "runtime" / "tracks" / t
            return _is_manual(tdir)

    track_entries = catalog.by_track(track)
    if not track_entries:
        return result

    deadline = now + max(tick_budget_seconds, 0.1)
    not_firing_log_state = _load_not_firing_state(state_path, now)

    for entry in track_entries:
        if time.time() >= deadline:
            # FR3 per-tick budget cap reached; defer remaining entries.
            emit_heartbeat(
                log_path,
                ts=now,
                track=track,
                kind="hp-observation-deferred",
                detail=entry.symptom_key,
            )
            result.deferred.append(entry.symptom_key)
            continue

        try:
            obs = observe_symptom(
                entry,
                state=state,
                now=now,
                http_poller=http_poller,
                log_reader=log_reader,
            )
        except Exception as e:  # pragma: no cover — defensive
            logger.warning(
                "[hp] observation failed for symptom=%s: %s", entry.symptom_key, e
            )
            continue

        if not obs.firing:
            # FR7: at most once per (symptom_key, hour).
            last_log = not_firing_log_state.get(entry.symptom_key, 0.0)
            if now - last_log >= NOT_FIRING_RATE_LIMIT_SECONDS:
                emit_heartbeat(
                    log_path,
                    ts=now,
                    track=track,
                    kind="hp-symptom-not-firing",
                    detail=entry.symptom_key,
                )
                not_firing_log_state[entry.symptom_key] = now
            result.not_firing.append(entry.symptom_key)
            continue

        # FR4 + INV-1 + DR3: dup-suppression pre-write check.
        existing_id = find_active_deliverable_for(
            entry.symptom_key, entry.owning_track, root=root
        )
        if existing_id is not None:
            emit_heartbeat(
                log_path,
                ts=now,
                track=track,
                kind="hp-suppress-duplicate",
                detail=f"{existing_id} {entry.symptom_key}",
            )
            result.suppressed.append((entry.symptom_key, existing_id))
            continue

        # DR6 + INV-5: disabled-track gating.
        try:
            disabled = bool(is_track_disabled(entry.owning_track))
        except Exception:  # pragma: no cover
            disabled = False
        if disabled:
            emit_heartbeat(
                log_path,
                ts=now,
                track=track,
                kind="hp-skip-disabled",
                detail=entry.symptom_key,
            )
            result.skipped_disabled.append(entry.symptom_key)
            continue

        # FR5: open.
        try:
            deliverable_id = open_deliverable(entry, obs, root=root, now=now)
        except Exception as e:
            logger.warning(
                "[hp] failed to open deliverable for symptom=%s: %s",
                entry.symptom_key, e,
            )
            continue

        emit_heartbeat(
            log_path,
            ts=now,
            track=track,
            kind="hp-opened",
            detail=f"{deliverable_id} {entry.symptom_key}",
        )
        result.opened.append((entry.symptom_key, deliverable_id))

    # Persist updated observation + not-firing-log state at end of phase.
    _save_observation_state(state_path, state)
    _save_not_firing_state(state_path, not_firing_log_state)

    # INV-2: return result for tests; tick.py discards.
    return result


# ------------------------------------------------------------------
# Not-firing rate-limit state (FR7)
# ------------------------------------------------------------------


def _not_firing_state_path(observation_state_path: Path) -> Path:
    return observation_state_path.with_name(
        observation_state_path.stem + "-not-firing-log.yaml"
    )


def _load_not_firing_state(
    observation_state_path: Path, now: float
) -> dict[str, float]:
    """Load the (symptom_key → last-emit epoch) map. Prune entries older
    than the rate-limit window."""
    p = _not_firing_state_path(observation_state_path)
    if not p.exists():
        return {}
    try:
        raw = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    except (yaml.YAMLError, OSError):
        return {}
    out: dict[str, float] = {}
    cutoff = now - NOT_FIRING_RATE_LIMIT_SECONDS * 4
    for sk, ts in raw.items():
        try:
            ts_f = float(ts)
        except (TypeError, ValueError):
            continue
        if ts_f >= cutoff:
            out[sk] = ts_f
    return out


def _save_not_firing_state(
    observation_state_path: Path, state: dict[str, float]
) -> None:
    p = _not_firing_state_path(observation_state_path)
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(p.suffix + ".tmp")
        tmp.write_text(
            yaml.safe_dump(
                {k: float(v) for k, v in state.items()},
                sort_keys=True,
                default_flow_style=False,
            ),
            encoding="utf-8",
        )
        os.replace(str(tmp), str(p))
    except OSError:
        pass


# ------------------------------------------------------------------
# Catalog cache (module-level so reload_if_changed can pre-cache)
# ------------------------------------------------------------------


_catalog_cache: Catalog | None = None


def get_catalog_for_tick(root: Path) -> Catalog | None:
    """Reload-aware catalog accessor used by `tick.py` at Step 4.

    Returns None when the catalog file is missing OR when a malformed
    reload occurred and there was no prior valid state (INV-4 spirit:
    fail-soft to "no symptoms loaded" only when no prior state existed)."""
    global _catalog_cache
    catalog_path = policy_file(CATALOG_REL_PATH.name, root)
    fresh, reloaded, err = reload_if_changed(_catalog_cache, catalog_path)
    if err is not None:
        logger.warning(
            "[hp] catalog reload failed; preserving prior state: %s", err
        )
    if reloaded:
        _catalog_cache = fresh
    elif _catalog_cache is None:
        _catalog_cache = fresh  # first-load success
    return _catalog_cache


def reset_catalog_cache() -> None:
    """Drop the module-level catalog cache (used by tests)."""
    global _catalog_cache
    _catalog_cache = None
