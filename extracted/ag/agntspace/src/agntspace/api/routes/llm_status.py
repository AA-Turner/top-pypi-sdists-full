"""LLM status aggregator — one endpoint for the dashboard panel.

Combines live state (provider health, active model, pending work, last error)
with an error-pattern diagnosis so the UI can show actionable guidance instead
of raw tracebacks. Also exposes a manual "reconcile local tiers" action.
"""

from __future__ import annotations

import asyncio
import logging
import subprocess
import time
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Request

from agntspace.agent_execution.feature import subscription_backend_enabled
from agntspace.infra.process_flags import no_window_kwargs
from agntspace.llm.ollama_discovery import OLLAMA_BASE

log = logging.getLogger(__name__)

router = APIRouter(prefix="/llm", tags=["llm"])

# ── Probe cache ──────────────────────────────────────────────────────────
# /api/llm/status is polled every 15s by the dashboard. The probes inside
# (nvidia-smi, ollama ps, ollama /api/tags, ModelRouter YAML load) are
# blocking subprocess + sync httpx calls. Even when offloaded via
# asyncio.to_thread (so the event loop is free), each call still costs
# 50-300ms wall time and a Windows console flash. Cache the results for
# a short window so 4-second-apart polls share one probe round.
_PROBE_CACHE: dict[str, Any] = {
    "ts": 0.0,
    "gpu": None,
    "installed_models": [],
    "ollama_online": False,
    "tier_map": {},
}
# 20-second TTL: the dashboard's LLMStatusCard polls /api/llm/status every
# 15s — the prior 5.0s TTL meant EVERY poll missed the cache and re-ran the
# blocking probes (GPU subprocess + Ollama httpx + a throwaway ModelRouter
# whose __init__ re-parsed the full routing YAML set — the "Model routing
# loaded" log trio every 15s, 2026-07-21). Same TTL≤poll-interval class the
# _LOCAL_STACK_CACHE comment below already documents.
_PROBE_TTL = 20.0

# /api/llm/local-stack has its own cache because it does MORE work per call
# (Ollama /api/tags, /api/ps, models.yaml read, cost_log SQL aggregate,
# PowerShell driver probe). Worst-case per-call: 16+ seconds. Polled every
# 10s by the Local Models panel.
_LOCAL_STACK_CACHE: dict[str, Any] = {"ts": 0.0, "data": None}
# 60-second TTL: the dashboard's Local Models panel polls this every
# ~10s. Prior 8s TTL meant every poll missed the cache and triggered a
# fresh Ollama+driver probe (~4.5s blocking work via to_thread). Local
# model state genuinely doesn't change between consecutive 10s polls —
# you don't pull or load new models that fast. 60s strikes the balance:
# user perceives it as live (model count + loaded state refresh within
# a minute of changing), but burst polling shares one probe.
_LOCAL_STACK_TTL = 60.0


def invalidate_local_stack_cache() -> None:
    """Drop the local-stack cache so the next /api/llm/local-stack call
    re-probes Ollama. Public so settings + capabilities routes (which
    mutate the underlying state via model-tier rewrites, model
    pull/delete, semantic-search install) can call it after their
    mutation lands.

    Without invalidation, the dashboard's Local Models panel can lag a
    mutation by up to 60 seconds (the TTL). The CI guard
    (tests/arch/test_cache_invalidation_present.py) requires every
    cache in api/routes/ to be invalidatable. Single-slot dict, not
    per-app keyed — there's exactly one local Ollama instance per
    process, so resetting ts to 0.0 is sufficient. Setting data to
    None too keeps the fallback path (data-or-defaults) honest.
    """
    _LOCAL_STACK_CACHE["ts"] = 0.0
    _LOCAL_STACK_CACHE["data"] = None


def invalidate_probe_cache() -> None:
    """Drop the /api/llm/status probe cache so the next dashboard poll
    re-runs nvidia-smi / ollama ps / ollama /api/tags / ModelRouter
    YAML load.

    The probe cache holds the SAME underlying state as
    ``_LOCAL_STACK_CACHE`` (installed_models, tier_map, ollama_online,
    gpu) but at a different shape and serving a different endpoint.
    Both caches MUST drop on the same mutator — otherwise
    ``/api/llm/status`` and ``/api/llm/local-stack`` disagree on
    "what models are installed" for up to 5 seconds after a mutation,
    which is exactly the kind of silent-state-drift bug Rule 20 forbids.

    5s TTL is short but not zero — caching this cache too was a
    deliberate architectural choice (subprocess probes are slow + flash
    a Windows console window per call); invalidating it on real
    mutations is the right way to keep dashboards honest without
    sacrificing the burst-poll-share optimization.
    """
    _PROBE_CACHE["ts"] = 0.0
    # Don't clear the sub-fields — the cache uses (now - ts) < TTL as
    # the freshness check, and ts=0.0 in the far past makes the check
    # always false. Sub-fields stay readable as a "last-known" fallback
    # but are never returned because the ts gate fails first.


# Driver health is essentially immutable on the timescale of a session
# (you don't update GPU drivers between dashboard polls). Cache it MUCH
# longer to absorb any PowerShell launch hiccup.
_DRIVER_CACHE: dict[str, Any] = {"ts": 0.0, "data": None}
_DRIVER_TTL = 300.0  # 5 minutes


# ── Quiet subprocess on Windows ──────────────────────────────────────────
# Without CREATE_NO_WINDOW the subprocess flashes a console window each call.
# When the parent is pythonw.exe (no inherited console) every nvidia-smi /
# powershell / ollama ps call pops a visible cmd window for 50-200ms — which
# is exactly the "shell pulses every 2s" symptom the user reported once
# the LLM-status + local-stack panels started polling these helpers regularly.
# Always pass ``**_no_window_kwargs()`` to subprocess.run / Popen on background
# poll paths.

def _no_window_kwargs() -> dict[str, Any]:
    # Delegates to the single source of truth in infra.process_flags so the
    # CREATE_NO_WINDOW literal lives in exactly one place.
    return no_window_kwargs()


# ── GPU / VRAM detection ─────────────────────────────────────────────────
# Best-effort: try nvidia-smi first, then fall back to Ollama's ps output.
# Returns None when no GPU is detected. Never raises.

def _detect_gpu() -> dict[str, Any] | None:
    """Detect GPU name and VRAM via nvidia-smi or ollama ps."""
    # Try nvidia-smi (NVIDIA GPUs)
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total,memory.used,memory.free",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=5,
            **_no_window_kwargs(),
        )
        if out.returncode == 0 and out.stdout.strip():
            gpus = []
            for line in out.stdout.strip().splitlines():
                parts = [p.strip() for p in line.split(",")]
                if len(parts) >= 4:
                    gpus.append({
                        "name": parts[0],
                        "vram_total_mb": int(float(parts[1])),
                        "vram_used_mb": int(float(parts[2])),
                        "vram_free_mb": int(float(parts[3])),
                    })
            if gpus:
                return {"source": "nvidia-smi", "gpus": gpus}
    except (FileNotFoundError, subprocess.TimeoutExpired, Exception):
        pass

    # Fallback: check ollama ps for running model VRAM usage
    try:
        out = subprocess.run(
            ["ollama", "ps"],
            capture_output=True, text=True, timeout=5,
            **_no_window_kwargs(),
        )
        if out.returncode == 0 and out.stdout.strip():
            lines = out.stdout.strip().splitlines()
            if len(lines) > 1:  # header + at least one model
                return {"source": "ollama-ps", "raw": out.stdout.strip()}
    except (FileNotFoundError, subprocess.TimeoutExpired, Exception):
        pass

    return None


# ── Error → diagnosis, via the shared Rule 26 catalog ──────────────────────
# This module used to carry its own 7-entry regex table of headlines and advice.
# It was a Rule 12 violation (strategy in Python) AND a second source of truth
# for something the failure-remediation catalog already answers — so a
# "connection refused" got one wording here and a different one on /logs.
# The table now lives in
# defaults/skills/_meta/failure-remediation/config/catalog.yaml.
#
# The legacy `{code, headline, advice, action}` shape is still emitted, derived
# from the catalog result, because the dashboard card reads those fields. The
# richer `cause` + `remedies` are emitted alongside it.

# Catalog rule ids meaning "the provider could not be reached". Both the
# current id and the pre-catalog one, so a rename degrades to over-recovering
# rather than silently never recovering.
_UNREACHABLE_CODES: frozenset[str] = frozenset({"llm_unreachable", "provider_unreachable"})  # arch:deterministic — coupling to catalog rule ids, test-locked


def _diagnose(error: str, catalog: Any | None) -> dict[str, Any] | None:
    """Explain an LLM error using the shared remediation catalog.

    Returns the legacy diagnosis shape plus the Rule 26 fields:
    ``{code, headline, advice, action, cause, remedies}``.

    ``headline`` and ``cause`` are deliberately the SAME string — one error,
    one explanation, wherever it surfaces. ``advice`` is the manual remedies
    joined, and ``action`` is the first auto remedy this catalog offers, so the
    card's existing repair button keeps working unchanged.
    """
    if not error:
        return None
    if catalog is None:
        # No catalog: say so rather than invent guidance (the card still shows
        # the raw error, which is more honest than a fabricated headline).
        return None

    result = catalog.explain("", error)
    manual = [r for r in result.remedies if r.kind != "auto"]
    auto = [r for r in result.remedies if r.kind == "auto"]

    advice_parts: list[str] = []
    for remedy in manual:
        advice_parts.append(
            f"{remedy.label}. {remedy.detail}" if remedy.detail else f"{remedy.label}."
        )

    return {
        "code": result.rule_id,
        "headline": result.cause,
        "advice": " ".join(advice_parts),
        "action": auto[0].action if auto else None,
        "cause": result.cause,
        "remedies": [r.as_dict() for r in result.remedies],
    }


def _run_blocking_probes(mode: str, provider: str, settings_active_model: str, settings_skills_dir: Any, settings_quality_profile: str, need_tier_map: bool = True) -> dict[str, Any]:
    """Run the blocking probes (subprocess, sync httpx, YAML load) in one thread.

    Returns ``{"gpu", "installed_models", "ollama_online", "tier_map"}``.
    Always succeeds — every sub-probe is independently try/except'd.
    Called via ``asyncio.to_thread`` so the event loop stays free.
    """
    # Tier map — FALLBACK ONLY (2026-07-21). The route reads the tier map
    # from the boot ModelRouter on app.state; constructing a throwaway
    # router here re-parses the whole routing YAML set, which used to
    # happen on every dashboard poll (the "Model routing loaded" trio at
    # 15s cadence). Only pay that when the caller had no cached router
    # (early boot / minimal installs / tests).
    tier_map: dict[str, str] = {}
    if need_tier_map:
        try:
            from agntspace.llm.model_router import ModelRouter
            mr = ModelRouter(
                provider=provider,
                profile="local" if mode == "local" else settings_quality_profile,
                default_model=settings_active_model,
                skills_dir=settings_skills_dir,
                mode=mode,
            )
            tier_map = mr.get_profile_summary() or {}
        except Exception:
            pass

    # Installed Ollama models (sync httpx.get inside _installed_models).
    installed_models: list[str] = []
    ollama_online = False
    if mode == "local":
        try:
            from agntspace.llm.ollama_discovery import _installed_models
            installed = _installed_models()
            installed_models = [m["name"] for m in installed]
            ollama_online = bool(installed_models)
        except Exception:
            pass

    # GPU detection (subprocess.run × up to 2).
    gpu_info: dict[str, Any] | None = None
    if mode == "local":
        gpu_info = _detect_gpu()

    return {
        "gpu": gpu_info,
        "installed_models": installed_models,
        "ollama_online": ollama_online,
        "tier_map": tier_map,
    }


@router.get("/status")
async def llm_status(request: Request) -> dict:
    """Aggregated LLM status for the dashboard panel."""
    from agntspace.infra.config import get_settings
    settings = get_settings()

    # LLM instance isn't cached on app.state — pull live state from the
    # agent's provider and the work queue (populated by heartbeat pings).
    agent = getattr(request.app.state, "agent", None)
    llm = getattr(agent, "_llm", None) if agent else None
    wq = getattr(request.app.state, "work_queue", None)
    error_logger = getattr(request.app.state, "error_logger", None)

    mode = settings.llm.mode
    provider = settings.llm.local_provider if mode == "local" else settings.llm.cloud_provider

    active_model = "unknown"
    last_error = ""
    provider_healthy = True
    if llm:
        active_model = getattr(llm, "model_name", "") or getattr(llm, "_model", "") or active_model
        last_error = getattr(llm, "last_error", "") or ""
        provider_healthy = bool(getattr(llm, "healthy", True))

    pending_jobs = 0
    wq_healthy = True
    if wq:
        wq_healthy = bool(getattr(wq, "llm_healthy", True))
        # Heartbeat writes the active model into the work queue; prefer it
        # when we don't have a better source.
        wq_model = getattr(wq, "active_model", "") or ""
        if (not active_model or active_model == "unknown") and wq_model:
            active_model = wq_model
        try:
            status = await wq.get_status()
            pending_jobs = int(status.get("total_pending", 0))
        except Exception:
            pass

    # Recent LLM-ish errors from the error log (non-blocking)
    recent_errors: list[dict[str, Any]] = []
    if error_logger:
        try:
            rows = await error_logger.get_errors(
                limit=5,
                source="llm",
                resolved=False,
            )
            recent_errors = [
                {
                    "id": r["id"],
                    "timestamp": r["timestamp"],
                    "level": r["level"],
                    "source": r["source"],
                    "message": r["message"],
                }
                for r in rows
            ]
        except Exception:
            pass

    # Fall back to the freshest recent error message if llm.last_error is empty
    if not last_error and recent_errors:
        last_error = recent_errors[0]["message"]

    # Tier map / installed models / GPU — all blocking I/O.
    # 1) Prefer the cached ModelRouter on app.state when available — avoids
    #    YAML reloads on every dashboard poll.
    # 2) For everything else, run the blocking probes off-loop via
    #    asyncio.to_thread, with a short cache so 15s-poll bursts share one round.
    tier_map: dict[str, str] = {}
    cached_router = getattr(request.app.state, "model_router", None)
    if cached_router is not None:
        try:
            tier_map = cached_router.get_profile_summary() or {}
        except Exception:
            tier_map = {}

    now = time.monotonic()
    if (now - _PROBE_CACHE["ts"]) < _PROBE_TTL and _PROBE_CACHE["ts"] > 0:
        probe = {
            "gpu": _PROBE_CACHE["gpu"],
            "installed_models": _PROBE_CACHE["installed_models"],
            "ollama_online": _PROBE_CACHE["ollama_online"],
            "tier_map": _PROBE_CACHE["tier_map"],
        }
    else:
        try:
            probe = await asyncio.to_thread(
                _run_blocking_probes,
                mode,
                provider,
                settings.active_model,
                settings.skills_dir,
                settings.llm.quality_profile,
                # Fallback router only when the cached one gave us nothing.
                not tier_map,
            )
        except Exception:
            probe = {"gpu": None, "installed_models": [], "ollama_online": False, "tier_map": {}}
        _PROBE_CACHE["ts"] = now
        _PROBE_CACHE["gpu"] = probe["gpu"]
        _PROBE_CACHE["installed_models"] = probe["installed_models"]
        _PROBE_CACHE["ollama_online"] = probe["ollama_online"]
        _PROBE_CACHE["tier_map"] = probe["tier_map"]

    # Prefer the cached-router tier_map (always live); fall back to probe value.
    if not tier_map:
        tier_map = probe["tier_map"]
    installed_models: list[str] = probe["installed_models"]
    ollama_online: bool = probe["ollama_online"]

    healthy = provider_healthy and wq_healthy and not last_error

    # In local mode, suppress stale errors when Ollama is actually online now.
    diagnosis = (
        _diagnose(last_error, getattr(request.app.state, "remediation_catalog", None))
        if not healthy
        else None
    )
    if diagnosis and mode == "local" and ollama_online:
        stale = False
        # `code` is now the catalog's rule id. The two ids below are a COUPLING
        # to catalog.yaml: renaming either rule there silently disables this
        # stale-error recovery (the comparison just stops matching, with no
        # error). `_UNREACHABLE_CODES` carries the historic id alongside the
        # current one so an in-flight rename degrades to "recovers anyway"
        # rather than "stops recovering". Test-locked.
        if diagnosis["code"] == "model_missing":
            # Model might have been pulled since the error was recorded.
            bare_model = active_model.split("/", 1)[-1] if "/" in active_model else active_model
            if bare_model in installed_models:
                stale = True
        elif diagnosis["code"] in _UNREACHABLE_CODES:
            # Ollama is online now — the "cannot reach" error is stale.
            stale = True
        if stale:
            healthy = True
            diagnosis = None
            last_error = ""
            if llm:
                llm._healthy = True  # noqa: SLF001
                llm._last_error = ""  # noqa: SLF001

    # GPU/VRAM detection — already done in the off-loop probe above.
    gpu_info: dict[str, Any] | None = probe["gpu"]

    return {
        "mode": mode,
        "provider": provider,
        "active_model": active_model,
        "healthy": healthy,
        "provider_healthy": provider_healthy,
        "queue_healthy": wq_healthy,
        "last_error": last_error,
        "pending_jobs": pending_jobs,
        "tier_map": tier_map,
        "installed_models": installed_models,
        "ollama_online": ollama_online if mode == "local" else None,
        "recent_errors": recent_errors,
        "diagnosis": diagnosis,
        "gpu": gpu_info,
    }


@router.post("/reconcile-tiers")
async def reconcile_tiers(request: Request) -> dict:
    """Re-run local tier reconciliation against the live Ollama instance.

    Rewrites `models.yaml` if any tier points to a missing model. Reloads the
    live `ModelRouter` so the change takes effect without a restart.
    """
    from agntspace.infra.config import get_settings
    settings = get_settings()

    if settings.llm.mode != "local":
        raise HTTPException(400, "Tier reconciliation only applies in local mode")

    from agntspace.llm.ollama_discovery import reconcile_local_tiers
    result = reconcile_local_tiers(settings.skills_dir)

    # Reload the running ModelRouter so background services see the new map
    mr = getattr(request.app.state, "model_router", None)
    if mr is not None and result.get("status") in ("updated", "unchanged"):
        try:
            mr._load(settings.skills_dir)  # noqa: SLF001
            result["router_reloaded"] = True
        except Exception as exc:
            log.warning("ModelRouter reload failed: %s", exc)
            result["router_reloaded"] = False

    # Clear stale provider health state — the old "model not found" error
    # is no longer relevant after reconciliation remapped the tiers.
    agent = getattr(request.app.state, "agent", None)
    llm = getattr(agent, "_llm", None) if agent else None
    if llm and result.get("status") in ("updated", "unchanged"):
        llm._healthy = True  # noqa: SLF001
        llm._last_error = ""  # noqa: SLF001
        result["provider_health_cleared"] = True

    # Invalidate both llm_status caches so the next dashboard poll sees
    # the new tier_map without waiting for either TTL. The two caches
    # serve different endpoints (/status vs /local-stack) but cache
    # overlapping state — both MUST drop on the same mutation.
    if result.get("status") in ("updated", "unchanged"):
        invalidate_local_stack_cache()
        invalidate_probe_cache()

    return result


# ── Local-stack dashboard ────────────────────────────────────────────────
#
# Gives the UI a single aggregated view of "what local LLM infrastructure
# do I have, what's active right now, what's each model being used for."
# Intentionally always-available regardless of cloud/local mode, because
# even cloud-mode users run Ollama for bge-m3 embeddings and deserve to
# see that stack rather than have it feel invisible.

def _ollama_ps() -> list[dict[str, Any]]:
    """Query Ollama's /api/ps for currently-loaded models.

    Returns [] on any error. Each entry has ``name``, ``size_vram`` (bytes),
    ``expires_at`` (ISO string when the model will unload if idle).
    """
    try:
        import httpx
        with httpx.Client(timeout=3.0) as client:
            r = client.get(f"{OLLAMA_BASE}/api/ps")
            if r.status_code != 200:
                return []
            data = r.json()
            return [
                {
                    "name": m.get("name", ""),
                    "size_vram": m.get("size_vram", 0),
                    "expires_at": m.get("expires_at", ""),
                }
                for m in data.get("models", [])
            ]
    except Exception:
        return []


def _ollama_tags() -> list[dict[str, Any]]:
    """Query Ollama /api/tags for installed models. [] on error."""
    try:
        import httpx
        with httpx.Client(timeout=3.0) as client:
            r = client.get(f"{OLLAMA_BASE}/api/tags")
            if r.status_code != 200:
                return []
            data = r.json()
            return list(data.get("models", []))
    except Exception:
        return []


def _tier_assignments(skills_dir) -> dict[str, str]:
    """Read local.ollama tier -> model map from models.yaml.

    Returns ``{tier_name: model_name}``. Empty dict on any error, so callers
    just render "unassigned" for every model instead of breaking.
    """
    try:
        import yaml
        p = skills_dir / "_meta" / "model-routing" / "config" / "models.yaml"
        if not p.is_file():
            return {}
        doc = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
        return dict(doc.get("profiles", {}).get("local", {}).get("ollama", {}))
    except Exception:
        return {}


async def _usage_per_model(db) -> dict[str, dict[str, Any]]:
    """Aggregate cost_log by model: call count, last-used, tokens.

    Returns ``{model_name: {calls, last_used, input_tokens, output_tokens}}``.
    Empty on any error — usage is nice-to-have, not load-bearing.
    """
    if db is None:
        return {}
    try:
        # cost_log's time column is `timestamp` (UTC ISO) — this query said
        # MAX(ts) against app.state.db (the WRONG database — cost_log lives
        # in audit.db) from its first day, so the bare `except` below
        # returned {} on every call and each Local Models row showed
        # calls: 0 / no last-used for the feature's whole life. Fixed
        # 2026-08-12; the caller now passes audit_db_read.
        q = (
            "SELECT model, COUNT(*) AS calls, MAX(timestamp) AS last_used, "
            "  SUM(input_tokens) AS in_tokens, SUM(output_tokens) AS out_tokens "
            "FROM cost_log GROUP BY model"
        )
        async with db.execute(q) as cursor:
            rows = await cursor.fetchall()
        out: dict[str, dict[str, Any]] = {}
        for row in rows:
            # rows may be tuples OR sqlite.Row — index works on both
            model = row[0] or ""
            if not model:
                continue
            out[model] = {
                "calls": int(row[1] or 0),
                "last_used": row[2] or "",
                "input_tokens": int(row[3] or 0),
                "output_tokens": int(row[4] or 0),
            }
        return out
    except Exception:
        return {}


def _embedding_activity() -> dict[str, Any]:
    """Peek at OllamaEmbedModel's per-process activity counters.

    The singleton EmbeddingsService maintains a lightweight in-memory record
    of recent calls so the UI can render the "⚡ Active" pulse even though
    embedding traffic doesn't currently flow through cost_log. Returns an
    empty dict when the service isn't wired or has no activity yet.
    """
    try:
        from agntspace.vault import embeddings as _emb
        return {
            "total_calls": getattr(_emb, "_total_embed_calls", 0),
            "last_call_iso": getattr(_emb, "_last_embed_call_iso", ""),
            "last_model": getattr(_emb, "_last_embed_model", ""),
        }
    except Exception:
        return {}


def _driver_health() -> dict[str, Any] | None:
    """Best-effort GPU driver staleness check (Windows only).

    Returns ``{name, driver_version, driver_date, stale_days, warning}``
    or ``None`` when we can't introspect (non-Windows, no GPU, failure).
    """
    import sys
    if sys.platform != "win32":
        return None
    try:
        import subprocess
        result = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command",
             "Get-CimInstance Win32_VideoController | "
             "Select-Object Name, DriverVersion, DriverDate | "
             "ConvertTo-Json -Compress"],
            capture_output=True, text=True, timeout=10,
            **_no_window_kwargs(),
        )
        if result.returncode != 0 or not result.stdout.strip():
            return None
        import json as _json
        from datetime import datetime
        data = _json.loads(result.stdout)
        if isinstance(data, dict):
            data = [data]
        gpus: list[dict[str, Any]] = []
        now = datetime.now()
        for gpu in data:
            name = gpu.get("Name", "")
            version = gpu.get("DriverVersion", "")
            raw_date = gpu.get("DriverDate", "")
            stale_days: int | None = None
            try:
                # PowerShell returns "/Date(epoch_ms)/"
                import re as _re
                m = _re.search(r"(\d{10,13})", str(raw_date))
                if m:
                    ms = int(m.group(1))
                    dt = datetime.fromtimestamp(ms / 1000)
                    stale_days = (now - dt).days
            except Exception:
                pass
            warn = ""
            if stale_days is not None and stale_days > 90:
                warn = f"Driver is {stale_days} days old — update recommended"
            gpus.append({
                "name": name,
                "driver_version": version,
                "stale_days": stale_days,
                "warning": warn,
            })
        return {"gpus": gpus}
    except Exception:
        return None


def _build_local_stack_blocking(skills_dir) -> dict[str, Any]:
    """Pure sync helper — runs every blocking probe in one thread.

    Returns ``{tags, loaded, tier_map, embed_model, driver}`` so the caller
    can do the cheap dict-shaping work back on the loop without waiting
    for any subprocess or sync-httpx round trip.
    """
    tags = _ollama_tags()
    loaded = _ollama_ps()
    tier_map = _tier_assignments(skills_dir)
    try:
        from agntspace.vault.embeddings import DEFAULT_EMBED_MODEL
        embed_model = DEFAULT_EMBED_MODEL
    except Exception:
        embed_model = "bge-m3"

    # Driver health: cache 5 min — drivers don't change between dashboard polls.
    now = time.monotonic()
    if (now - _DRIVER_CACHE["ts"]) < _DRIVER_TTL and _DRIVER_CACHE["data"] is not None:
        driver = _DRIVER_CACHE["data"]
    else:
        driver = _driver_health()
        _DRIVER_CACHE["ts"] = now
        _DRIVER_CACHE["data"] = driver

    return {
        "tags": tags,
        "loaded": loaded,
        "tier_map": tier_map,
        "embed_model": embed_model,
        "driver": driver,
    }


@router.get("/local-stack")
async def get_local_stack(request: Request) -> dict:
    """Comprehensive status of local LLM infrastructure.

    Returns installed models, tier assignments, VRAM status, usage stats,
    Ollama process info, and driver warnings. Always safe to call — degrades
    gracefully when Ollama is offline, the cost DB is missing, or the user
    is on a non-Windows platform.

    Blocking work (Ollama HTTP probes, models.yaml load, PowerShell driver
    query) runs off the asyncio loop via to_thread, AND the whole bundle
    is cached for 8s — every endpoint queueing behind this call previously
    saw 100+ second waits because each invocation took 5-15s and they
    serialised on the loop. With the cache + to_thread, a 10s-poll burst
    pays the probe cost ONCE.
    """
    from agntspace.infra.config import get_settings
    settings = get_settings()

    # 60-second probe cache: returns a cached snapshot when fresh, runs the
    # blocking probes off-loop when stale.
    #
    # 2026-05-01 — added 5s outer timeout on the cold-cache probe. The blocking
    # helpers (Ollama HTTP probes + PowerShell driver query + subprocess calls)
    # can collectively take 25-30s on a cold call when Ollama is offline AND
    # NVIDIA driver query stalls. Pre-fix this blocked /api/system/busy and
    # turned the load indicator gray. With the 5s cap, we return whatever
    # PARTIAL data we have (or empty defaults) and re-probe on the next call,
    # so the user sees the LLM panel populate progressively instead of staring
    # at a 30-second spinner.
    now = time.monotonic()
    if (now - _LOCAL_STACK_CACHE["ts"]) < _LOCAL_STACK_TTL and _LOCAL_STACK_CACHE["data"] is not None:
        probe = _LOCAL_STACK_CACHE["data"]
    else:
        try:
            probe = await asyncio.wait_for(
                asyncio.to_thread(_build_local_stack_blocking, settings.skills_dir),
                timeout=5.0,
            )
        except (TimeoutError, Exception):
            # Either: (a) probe took >5s — return last-known data if any,
            # else empty defaults. The next call will retry the probe;
            # subsequent calls within 60s see the eventually-populated cache.
            probe = _LOCAL_STACK_CACHE["data"] or {
                "tags": [], "loaded": [], "tier_map": {},
                "embed_model": "bge-m3", "driver": None,
            }
        _LOCAL_STACK_CACHE["ts"] = now
        _LOCAL_STACK_CACHE["data"] = probe

    tags = probe["tags"]
    loaded = probe["loaded"]
    tier_map = probe["tier_map"]
    embed_model = probe["embed_model"]
    driver = probe["driver"]

    loaded_names = {m["name"] for m in loaded}
    loaded_by_name = {m["name"]: m for m in loaded}

    # Invert: model -> tier. A model can be in multiple tiers (e.g. same name
    # mapped to both "reasoning" and "capable"); keep them all.
    model_to_tiers: dict[str, list[str]] = {}
    for tier, name in tier_map.items():
        model_to_tiers.setdefault(name, []).append(tier)

    # cost_log lives in audit.db — app.state.db is the app database and made
    # this aggregate silently empty (see the note inside _usage_per_model).
    db = getattr(request.app.state, "audit_db_read", None) or getattr(request.app.state, "audit_db", None)
    usage = await _usage_per_model(db)

    # Embedding activity is tracked in-memory by OllamaEmbedModel — it does
    # NOT write to cost_log (would multiply row volume by 100x+ on heavy
    # ingest). Read it once and overlay onto whichever model IS the
    # embedding model so its row reports accurate "last used" + call count
    # instead of the cost_log default of "never". Without this overlay
    # bge-m3 looks idle while embeddings are firing constantly during
    # ingest / graph build / chat — the contradiction the LLM panel's
    # "Embeddings only" badge would otherwise expose.
    emb_activity = _embedding_activity()
    emb_last_call = emb_activity.get("last_call_iso", "") or ""
    emb_total_calls = int(emb_activity.get("total_calls", 0) or 0)

    # Build per-model records
    models_out = []
    for m in tags:
        name = m.get("name", "")
        bare = name.split(":")[0]
        # Match usage whether stored as bare or tagged
        u = usage.get(name) or usage.get(bare) or {}
        tiers = model_to_tiers.get(name) or model_to_tiers.get(bare, [])
        role: list[str] = list(tiers)
        is_embed = bare == embed_model or name.startswith(f"{embed_model}:")
        if is_embed:
            role.append("embeddings")
        if not role:
            role.append("unassigned")

        # Resolve last-used + call-count: cost_log is the source for chat,
        # embedding_activity is the source for embeddings. When a model
        # serves both (rare — same model wired to chat + embeddings) we
        # take the MAX timestamp + SUM of call counts so neither stream
        # gets erased.
        cost_last = u.get("last_used", "") or ""
        cost_calls = int(u.get("calls", 0) or 0)
        if is_embed and emb_last_call:
            last_used_iso = max(cost_last, emb_last_call) if cost_last else emb_last_call
            calls = cost_calls + emb_total_calls
        else:
            last_used_iso = cost_last
            calls = cost_calls

        details = m.get("details", {}) or {}
        loaded_info = loaded_by_name.get(name) or loaded_by_name.get(f"{bare}:latest")
        models_out.append({
            "name": name,
            "bare_name": bare,
            "size_bytes": m.get("size", 0),
            "parameter_size": details.get("parameter_size", ""),
            "quantization": details.get("quantization_level", ""),
            "family": details.get("family", ""),
            "tiers": tiers,
            "roles": role,
            "loaded": name in loaded_names,
            "vram_bytes": (loaded_info or {}).get("size_vram", 0),
            "expires_at": (loaded_info or {}).get("expires_at", ""),
            "calls": calls,
            "last_used_iso": last_used_iso,
            "input_tokens": u.get("input_tokens", 0),
            "output_tokens": u.get("output_tokens", 0),
        })
    # Sort: active/embeddings first, then by call count desc, then by size
    def _sort_key(m: dict) -> tuple:
        active = -1 if m["loaded"] else 0
        has_role = -1 if "unassigned" not in m["roles"] else 0
        return (active, has_role, -m["calls"], -m["size_bytes"])
    models_out.sort(key=_sort_key)

    # Ollama process info
    ollama_info: dict[str, Any] = {"running": bool(tags), "models_installed": len(tags)}

    total_disk_bytes = sum(m.get("size", 0) for m in tags)
    total_vram_bytes = sum((m.get("size_vram", 0) or 0) for m in loaded)

    # Hybrid routing snapshot — exposes which tiers (if any) are routed to
    # the local Ollama stack in cloud mode. Lets the UI show a "Routed"
    # badge + an explainer header so users understand WHY their qwen2.5
    # is going hot in cloud mode. Read directly from the loaded
    # ModelRouter so YAML edits propagate without restart.
    routing_block: dict[str, Any] = {
        "mode": settings.llm.mode,
        "cloud_use_local_for_tiers": [],
        "honor_prefer_local": False,
        "local_reachable": False,
    }
    try:
        mr = getattr(request.app.state, "model_router", None)
        if mr is not None:
            routing_block["cloud_use_local_for_tiers"] = sorted(mr._cloud_use_local_for_tiers)  # noqa: SLF001
            routing_block["honor_prefer_local"] = bool(mr._honor_prefer_local)  # noqa: SLF001
            # Cheap — uses the cached probe from ModelRouter (30s TTL).
            routing_block["local_reachable"] = bool(mr._local_reachable_cached())  # noqa: SLF001
    except Exception:
        # Routing visibility is nice-to-have. Never break the panel.
        pass

    return {
        "ollama": ollama_info,
        "models": models_out,
        "loaded_count": len(loaded),
        "total_count": len(tags),
        "total_disk_bytes": total_disk_bytes,
        "total_vram_bytes": total_vram_bytes,
        "embedding_model": embed_model,
        "embedding_activity": _embedding_activity(),
        "driver": driver,
        "routing": routing_block,
    }


@router.post("/local-stack/test/{model:path}")
async def test_local_model(request: Request, model: str) -> dict:
    """Fire a trivial prompt at a specific Ollama model and report round-trip.

    Returns ``{model, latency_ms, ok, error?, response}``. Warms up the
    model as a side effect — the NEXT call from AgntSpace will be fast
    because the model is now in VRAM.

    Times out after 60s (cold bge-m3 can take ~40s on first load).
    """
    import time
    try:
        import httpx
    except ImportError as exc:
        raise HTTPException(500, "httpx not installed") from exc

    payload = {
        "model": model,
        "prompt": "Say 'ok' in one word.",
        "stream": False,
        "options": {"num_predict": 8, "temperature": 0.0},
    }
    started = time.perf_counter()
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            r = await client.post(f"{OLLAMA_BASE}/api/generate", json=payload)
    except httpx.TimeoutException:
        return {
            "model": model,
            "ok": False,
            "error": "Timed out after 60s — GPU cold-start or driver issue",
            "latency_ms": int((time.perf_counter() - started) * 1000),
        }
    except httpx.ConnectError:
        return {
            "model": model,
            "ok": False,
            "error": f"Ollama not reachable at {OLLAMA_BASE} — is it running?",
            "latency_ms": 0,
        }
    except Exception as exc:
        return {
            "model": model,
            "ok": False,
            "error": f"Unexpected: {exc}",
            "latency_ms": int((time.perf_counter() - started) * 1000),
        }
    latency_ms = int((time.perf_counter() - started) * 1000)

    if r.status_code == 404:
        return {
            "model": model,
            "ok": False,
            "error": f"Model '{model}' not installed",
            "latency_ms": latency_ms,
        }
    if r.status_code != 200:
        return {
            "model": model,
            "ok": False,
            "error": f"Ollama returned HTTP {r.status_code}",
            "latency_ms": latency_ms,
        }
    try:
        data = r.json()
    except Exception:
        return {
            "model": model,
            "ok": False,
            "error": "Could not parse Ollama response",
            "latency_ms": latency_ms,
        }
    return {
        "model": model,
        "ok": True,
        "latency_ms": latency_ms,
        "response": (data.get("response") or "").strip()[:120],
        "eval_count": data.get("eval_count", 0),
        "load_duration_ms": int((data.get("load_duration", 0) or 0) / 1_000_000),
        "total_duration_ms": int((data.get("total_duration", 0) or 0) / 1_000_000),
    }


# Env-var fallback per provider — mirrors Settings.active_api_key but for an
# ARBITRARY provider (active_api_key only answers for the configured one).
_PROVIDER_ENV_KEYS: dict[str, str] = {  # arch:deterministic — provider→settings-field map, infrastructure not strategy
    "anthropic": "anthropic_api_key",
    "openai": "openai_api_key",
    "gemini": "gemini_api_key",
    "google": "gemini_api_key",  # legacy alias for the gemini provider key
    "xai": "xai_api_key",
}


@router.post("/cloud/test")
async def test_cloud_provider(request: Request) -> dict:
    """Fire a one-token prompt at a CLOUD provider and report the round-trip.

    The cloud sibling of ``POST /local-stack/test/{model}`` — lets the user
    verify an API key actually works right after saving it (no server
    restart needed: the test builds its own throwaway provider instead of
    using the active one).

    Body (all optional): ``{provider?: str, model?: str, api_key?: str}``
      - ``provider`` defaults to the configured ``llm.cloud_provider``.
      - ``api_key`` tests a key WITHOUT persisting it (the UI sends the
        typed-but-unsaved key so a user can verify before saving). When
        absent, the encrypted credential store is tried first, then the
        provider's env var.

    A saved-key test updates readiness for the exact model tested. An unsaved
    key is diagnostic only. Errors come back as ``ok: false`` with the
    provider layer's friendly message, not as HTTP 5xx.
    """
    from agntspace.llm.base import Message
    from agntspace.llm.factory import PROVIDER_CHAT_DEFAULTS
    from agntspace.llm.provider import UniversalProvider

    try:
        payload = await request.json()
    except Exception:
        payload = {}
    if not isinstance(payload, dict):
        payload = {}

    settings = getattr(request.app.state, "settings", None)
    configured = getattr(getattr(settings, "llm", None), "cloud_provider", "") or "anthropic"
    provider = str(payload.get("provider") or configured).strip().lower()

    model_name = PROVIDER_CHAT_DEFAULTS.get(provider)
    if not model_name:
        return {
            "ok": False,
            "provider": provider,
            "model": "",
            "latency_ms": 0,
            "key_source": None,
            "error": f"Unknown provider '{provider}'. Supported: "
                     + ", ".join(sorted(k for k in PROVIDER_CHAT_DEFAULTS if k != "google")),
        }
    requested_model = str(payload.get("model") or "").strip()
    if requested_model:
        # Model tests are explicitly requested, chargeable API calls. Bind the
        # tested target to the selected provider and reject malformed target
        # identities before resolving a key or contacting a provider.
        import re

        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}", requested_model.removeprefix(f"{provider}/")) or (
            "/" in requested_model and not requested_model.startswith(f"{provider}/")
        ):
            return {
                "ok": False, "provider": provider, "model": requested_model,
                "latency_ms": 0, "key_source": None,
                "error": "Model must belong to the selected provider.",
            }
    full_model = requested_model if requested_model.startswith(f"{provider}/") else f"{provider}/{requested_model or model_name}"

    # Key resolution: request body → encrypted credential store → env var.
    api_key = str(payload.get("api_key") or "").strip()
    key_source = "request" if api_key else None
    if not api_key:
        store = getattr(request.app.state, "credential_store", None)
        try:
            creds = store.get(provider) if store is not None else None
        except Exception:
            creds = None
        if creds and creds.get("api_key"):
            api_key = str(creds["api_key"]).strip()
            key_source = "credential_store"
    if not api_key:
        env_field = _PROVIDER_ENV_KEYS.get(provider, "")
        env_val = str(getattr(settings, env_field, "") or "").strip() if env_field else ""
        if env_val:
            api_key = env_val
            key_source = "environment"
    if not api_key:
        env_name = _PROVIDER_ENV_KEYS.get(provider, "openai_api_key").upper()
        return {
            "ok": False,
            "provider": provider,
            "model": full_model,
            "latency_ms": 0,
            "key_source": None,
            "error": f"No API key for {provider}. Save a key in Settings → LLM first "
                     f"(or set the {env_name} environment variable).",
        }

    # Throwaway provider: no fallback model (a test must judge THIS provider,
    # never silently succeed via failover), no thinking config (one-token
    # ping needs no reasoning budget).
    prov = UniversalProvider(model=full_model, api_key=api_key, fallback_model=None)
    started = time.perf_counter()
    ok = False
    try:
        resp = await asyncio.wait_for(
            prov.complete(
                messages=[Message(role="user", content="ping")],
                system="Reply with exactly: pong",
                max_tokens=10,
                temperature=0,
            ),
            timeout=45.0,
        )
        ok = True
    except TimeoutError:
        return {
            "ok": False,
            "provider": provider,
            "model": full_model,
            "latency_ms": int((time.perf_counter() - started) * 1000),
            "key_source": key_source,
            "error": "Timed out after 45s — provider reachable but very slow, or the network path is blocked.",
        }
    except Exception as exc:
        # The provider layer already maps auth/quota/network errors to
        # friendly messages (LLMError) — surface them verbatim.
        return {
            "ok": False,
            "provider": provider,
            "model": full_model,
            "latency_ms": int((time.perf_counter() - started) * 1000),
            "key_source": key_source,
            "error": str(exc)[:300],
        }
    finally:
        if key_source == "credential_store":
            store = getattr(request.app.state, "credential_store", None)
            record_probe = getattr(store, "record_inference_probe", None)
            if callable(record_probe):
                await asyncio.to_thread(record_probe, provider, api_key, full_model, ok=ok)
    return {
        "ok": True,
        "provider": provider,
        "model": getattr(resp, "model", "") or full_model,
        "latency_ms": int((time.perf_counter() - started) * 1000),
        "key_source": key_source,
        "response": (getattr(resp, "content", "") or "").strip()[:120],
    }


@router.get("/assignments")
async def get_assignments(request: Request) -> dict:
    """Read-only view of the free-model assignment map + the model each slot
    currently resolves to.

    ``enabled`` is the master flag; ``slots``/``agents``/``skills``/``workflows``/``fallbacks``
    are the configured maps; ``resolved`` is what ``assigned_model_for(slot)``
    yields right now — ``null`` means the slot is ``auto`` (or the flag is off),
    so the task inherits the tier/profile default. Powers the (future)
    assignments UI + the ``agntspace model assignments`` CLI. Never mutates.
    """
    model_router = getattr(request.app.state, "model_router", None)
    if model_router is None or not hasattr(model_router, "assignments_snapshot"):
        return {
            "enabled": False, "slots": {}, "agents": {},
            "skills": {}, "workflows": {}, "fallbacks": {}, "resolved": {},
            "requirements": {}, "warnings": [],
        }
    snap = model_router.assignments_snapshot()
    resolved: dict[str, Any] = {}
    for slot_name in snap.get("slots", {}):
        try:
            resolved[slot_name] = model_router.assigned_model_for(slot=slot_name)
        except Exception:
            resolved[slot_name] = None
    # H5 — surface capability warnings for the currently-loaded assignments so
    # the UI can flag a tool-critical slot pinned to a non-tool model.
    try:
        requirements = model_router.slot_requirements()
    except Exception:
        requirements = {}
    try:
        warnings = model_router.validate_assignments()
    except Exception:
        warnings = []
    try:
        tool_critical = model_router.tool_critical_slots()
    except Exception:
        tool_critical = []
    # H6 — surface privacy mode so the picker can grey cloud models.
    contract = getattr(request.app.state, "contract", None)
    privacy_local = False
    try:
        if contract is not None:
            privacy_local = getattr(contract.rules, "privacy_mode", "cloud") == "local"
    except Exception:
        privacy_local = False
    return {
        **snap, "resolved": resolved, "requirements": requirements,
        "warnings": warnings, "tool_critical": tool_critical,
        "privacy_local": privacy_local,
    }


async def model_catalog_snapshot(
    app,  # noqa: ANN001
    *,
    ollama_tags: list[dict[str, Any]] | None = None,
) -> dict:
    """Catalog of assignable models for the ModelPicker UI + the
    ``agntspace model models`` CLI.

    Returns two lists. ``cloud`` is every distinct provider/model declared
    across the quality/balanced/economy profiles; each entry is
    ``billing="paid"`` and runs only when the user picks it. ``local`` is
    the free catalog from ``ollama.free_models`` merged with whatever Ollama
    has installed: an unpulled tag is still listed, with ``installed=false``
    and the ``ollama pull`` command. ``auto_model`` is the free model Auto
    will use, or null when none is installed — Auto does not fall through
    to a paid model. Each entry carries ``tool_calling``, ``vision``, and
    ``ctx_window``. Read-only; never mutates.
    """
    model_router = getattr(app.state, "model_router", None)
    settings = getattr(app.state, "settings", None)
    skills_dir = getattr(settings, "skills_dir", None)

    # --- local catalog: installed tags merged with the free YAML list --------
    # OFF the event loop (2026-08-16). `_ollama_tags` is a sync httpx call;
    # awaited inline it held the loop for the whole probe — measured: with the
    # old `localhost` base this route took 2.3 s and /api/health went from
    # 3 ms to 2.1 s while it ran. Every module page fires this call in its
    # header (the ModuleAgents strip), so this one line stalled the whole
    # process on every page load. The merge itself does not probe again.
    installed_names: list[str] = []
    try:
        tags = ollama_tags
        if tags is None:
            tags = await asyncio.to_thread(_ollama_tags)
        for tag in tags:
            raw = (tag.get("name") or "").strip() if isinstance(tag, dict) else ""
            if raw:
                installed_names.append(raw)
    except Exception:
        installed_names = []

    from agntspace.llm.target_catalog import build_native_model_catalog

    native_catalog = build_native_model_catalog(model_router, installed_names)
    cloud = native_catalog["cloud"]
    local = native_catalog["local"]
    auto_model = native_catalog["auto_model"]
    suggest = native_catalog["suggest_pull"]

    # MCA1-02: additive provider-neutral identity.  Keep the legacy cloud/local
    # lists byte-compatible for existing pickers and clients; ``targets`` is
    # the richer identity used by new shared model-choice surfaces.  Building
    # it performs no provider call or chargeable capability probe.
    from agntspace.llm.target_catalog import CATALOG_SCHEMA_VERSION, build_model_targets

    llm_settings = getattr(settings, "llm", None)
    mode = str(getattr(llm_settings, "mode", "") or "")
    active_provider = str(
        getattr(
            llm_settings,
            "local_provider" if mode == "local" else "cloud_provider",
            "",
        )
        or ""
    )
    active_model = str(
        getattr(
            llm_settings,
            "local_model" if mode == "local" else "cloud_model",
            "",
        )
        or ""
    )
    agent = getattr(app.state, "agent", None)
    active_llm = getattr(agent, "_llm", None) if agent else None
    active_healthy = (
        bool(active_llm.healthy)
        if active_llm is not None and hasattr(active_llm, "healthy")
        else None
    )
    runtime_rows: list[dict[str, Any]] = []
    paired_nodes: list[dict[str, Any]] = []
    machine_service = getattr(app.state, "machine_service", None)
    if machine_service is not None:
        try:
            paired_nodes = (await machine_service.list_machines()).get("machines", [])
        except Exception:
            log.debug("Paired inference catalogue unavailable", exc_info=True)
    runtime_accounts = getattr(app.state, "agent_execution_accounts", None)
    if runtime_accounts is not None:
        try:
            runtime_rows = await runtime_accounts.target_rows()
        except Exception:
            log.debug("Runtime target catalogue unavailable", exc_info=True)
    runtime_service = getattr(app.state, "agent_execution_service", None)
    for row in runtime_rows:
        backend = str(row.get("backend") or "")
        if not subscription_backend_enabled(
            getattr(app.state, "settings", None), backend
        ):
            row["readiness"] = "incompatible"
            row["readiness_evidence"] = "subscription-agents-disabled"
            continue
        if row.get("readiness") != "ready":
            continue
        try:
            capabilities = await runtime_service.capabilities(backend)
        except Exception:
            row["readiness"] = "incompatible"
            row["readiness_evidence"] = "runtime-backend-not-registered"
            continue
        if capabilities.sandbox_profile in {"", "unavailable"}:
            row["readiness"] = "incompatible"
            row["readiness_evidence"] = "runtime-isolation-not-qualified"
            continue
        row["capabilities"] = {
            "tool_calling": "scoped" if capabilities.scoped_tools else "none",
            "operations": list(capabilities.supported_operations),
            "vision": "unknown",
            "ctx_window": 0,
            "evidence": capabilities.evidence or "runtime-capability-probe",
        }
    from agntspace.llm.selection_policy import supports_capability

    targets = build_model_targets(
        cloud=cloud,
        local=local,
        active_provider=active_provider,
        active_model=active_model,
        active_healthy=active_healthy,
        credential_store=getattr(app.state, "credential_store", None),
        runtimes=runtime_rows,
        paired_nodes=paired_nodes,
    )
    for target in targets:
        target["supports_chat_tools"] = supports_capability(target, "tool_calling")

    return {
        "cloud": cloud,
        "local": local,
        "count": len(cloud) + len(local),
        "auto_model": auto_model,
        "suggest_pull": suggest,
        "skills_dir": str(skills_dir) if skills_dir else None,
        "target_schema_version": CATALOG_SCHEMA_VERSION,
        "targets": targets,
        "location_context": {
            "browser": {"role": "browser_client", "execution_eligible": False},
            "owner_server": {"id": "owner", "role": "owner_server"},
            "inference_nodes": [
                {
                    "id": node.get("id"),
                    "name": node.get("name"),
                    "role": "paired_inference_node",
                    "online": bool(node.get("online")),
                    "inference": node.get("inference") or {},
                }
                for node in paired_nodes
            ],
        },
    }


@router.get("/models")
async def get_models(request: Request) -> dict:
    """Return the same current catalogue used for send-time admission."""
    # Keep the blocking Ollama HTTP probe visibly off the event loop.  The
    # snapshot helper accepts the already-probed rows so every consumer still
    # shares the same catalogue construction without hiding this route's
    # latency boundary from the structural guard.
    try:
        ollama_tags = await asyncio.to_thread(_ollama_tags)
    except Exception:
        ollama_tags = []
    return await model_catalog_snapshot(request.app, ollama_tags=ollama_tags)


@router.get("/aux-models")
async def get_aux_models(request: Request) -> dict:
    """Catalog for the adjacent-subsystem slots (free-model slices 7-8).

    The ``embedding`` and ``transcription`` slots drive FastEmbed/Ollama
    embeddings + Whisper STT — NOT the LLM provider — so they have their own
    small model lists. Shaped as ModelCatalog ({cloud, local}) so the same
    ModelPicker renders them. Read-only. Embedding models are the blessed
    Ollama embedding set; transcription models are the common local Whisper
    sizes. ``changing_embedding_reindexes`` flags the re-index cost for the UI.
    """
    embedding_local = [
        {"name": "bge-m3", "provider": "ollama", "kind": "local"},
        {"name": "nomic-embed-text", "provider": "ollama", "kind": "local"},
        {"name": "mxbai-embed-large", "provider": "ollama", "kind": "local"},
    ]
    transcription_local = [
        {"name": n, "provider": "whisper", "kind": "local"}
        for n in ("tiny", "base", "small", "medium", "large-v3")
    ]
    return {
        "embedding": {"cloud": [], "local": embedding_local},
        "transcription": {"cloud": [], "local": transcription_local},
        "changing_embedding_reindexes": True,
    }


_TIER_VALUES = {"auto", "inherit", "fast", "capable", "reasoning"}  # arch:deterministic — closed tier/sentinel vocabulary, technical identifiers (mirrors model_router._VALID_TIERS)


def _is_cloud_model(value: Any) -> bool:
    """True when an assignment value names a non-local (cloud) concrete model.

    Privacy-safe by construction: only ``ollama/*``, ``auto``/``inherit``, and
    tier names are treated as local-safe; ANY other concrete value counts as
    cloud (so an ambiguous bare name errs toward blocking under privacy mode)."""
    if not isinstance(value, str):
        return False
    v = value.strip().lower()
    if not v or v in _TIER_VALUES:
        return False
    return not v.startswith("ollama/")


def _cloud_assignment_offenders(merged: dict[str, Any]) -> set[str]:
    """Collect every cloud-model value across slots/agents/skills/workflows/fallbacks (H6)."""
    offenders: set[str] = set()
    for block_key in ("slots", "agents", "skills", "workflows"):
        block = merged.get(block_key)
        if isinstance(block, dict):
            for v in block.values():
                if _is_cloud_model(v):
                    offenders.add(str(v).strip())
    fb = merged.get("fallbacks")
    if isinstance(fb, dict):
        for chain in fb.values():
            if isinstance(chain, (list, tuple)):
                for v in chain:
                    if _is_cloud_model(v):
                        offenders.add(str(v).strip())
    return offenders


@router.put("/assignments")
async def put_assignments(request: Request) -> dict:
    """Write free-model assignments to the vault's assignments.yaml + hot-reload.

    Partial update: any of ``enabled`` / ``slots`` / ``agents`` / ``skills`` /
    ``workflows`` / ``fallbacks`` present in the body is merged over the current file; omitted
    blocks are untouched. Within a block a ``null`` / empty value clears that
    override (back to the tier default). ``slot_requirements`` (the H5 strategy)
    is never written through this API — it stays as shipped.

    Runs the H5 gate and returns ``warnings`` (NON-blocking — a user may
    deliberately pin a weak model). Hot-reloads via the settings hot-swap so the
    RoutingProvider facade is installed/removed per the new ``enabled`` flag and
    the router reloads the YAML — the change takes effect in this (web) process
    without a restart. Rule 13: emits a ``model_assignment_changed`` activity
    event. Rule 24: surfaced by the Settings -> LLM assignments page.
    """
    import os as _os

    import yaml

    model_router = getattr(request.app.state, "model_router", None)
    settings = getattr(request.app.state, "settings", None)
    skills_dir = getattr(settings, "skills_dir", None)
    if model_router is None or skills_dir is None:
        raise HTTPException(status_code=503, detail="Model router not available")

    try:
        body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Body must be JSON") from None
    if not isinstance(body, dict):
        raise HTTPException(status_code=400, detail="Body must be a JSON object")

    path = Path(skills_dir) / "_meta" / "model-routing" / "config" / "assignments.yaml"
    current: dict[str, Any] = {}
    try:
        if path.is_file():
            current = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except Exception:
        current = {}
    if not isinstance(current, dict):
        current = {}

    merged = dict(current)
    if "enabled" in body:
        merged["enabled"] = bool(body["enabled"])
    for block_key in ("slots", "agents", "skills", "workflows", "fallbacks"):
        if block_key not in body:
            continue
        incoming = body[block_key]
        if not isinstance(incoming, dict):
            raise HTTPException(status_code=400, detail=f"'{block_key}' must be an object")
        base_block = merged.get(block_key)
        base_block = dict(base_block) if isinstance(base_block, dict) else {}
        for k, v in incoming.items():
            if v is None or (isinstance(v, str) and not v.strip()):
                base_block.pop(str(k), None)  # clear override → tier default
            else:
                base_block[str(k)] = v
        merged[block_key] = base_block

    # ── H6 privacy guard ── reject cloud assignments when the contract's
    # privacy_mode is local — they'd route data off-device. Checked BEFORE the
    # write so a rejected save never touches disk.
    contract = getattr(request.app.state, "contract", None)
    privacy_local = False
    try:
        if contract is not None:
            privacy_local = getattr(contract.rules, "privacy_mode", "cloud") == "local"
    except Exception:
        privacy_local = False
    if privacy_local:
        offenders = _cloud_assignment_offenders(merged)
        if offenders:
            raise HTTPException(
                status_code=400,
                detail=(
                    "Privacy mode is local-only — these would route off-device: "
                    + ", ".join(sorted(offenders))
                    + ". Pick a local (ollama/…) model or 'auto'."
                ),
            )

    # ── H5 two-tier gate ── reject a tool-critical slot whose model (and its
    # fallback chain) can't meet its requirement; non-critical slots only warn.
    try:
        blocking = [w for w in model_router.validate_assignments(merged) if w.get("blocking")]
    except Exception:
        blocking = []
    if blocking:
        raise HTTPException(
            status_code=400,
            detail="Rejected: " + "; ".join(w["message"] for w in blocking),
        )

    # Atomic write (tmp + replace) so a crash mid-write can't corrupt the file.
    header = (
        "# Free model-per-task assignments — managed by Settings -> LLM.\n"
        "# enabled:false = pure tier/profile behavior. Per-value options:\n"
        "#   auto | fast|capable|reasoning | provider/model\n"
    )
    try:
        text = header + yaml.safe_dump(merged, sort_keys=False, allow_unicode=True)
        tmp = path.with_suffix(".yaml.tmp")
        tmp.write_text(text, encoding="utf-8")
        _os.replace(tmp, path)
    except Exception as e:  # noqa: BLE001 — surface a clean 500, don't leak a traceback
        raise HTTPException(status_code=500, detail=f"Failed to write assignments: {e}") from e

    # Hot-reload: reuse the settings hot-swap (installs/removes the facade per the
    # new flag + reloads router YAML). Fall back to a router-only reload so the
    # map still refreshes if the heavier swap fails.
    try:
        from agntspace.api.routes.settings import _hot_swap_llm
        _hot_swap_llm(request)
    except Exception:
        log.warning("put_assignments: hot-swap after save failed", exc_info=True)
        try:
            model_router._load(skills_dir)  # noqa: SLF001
        except Exception:
            log.debug("put_assignments: router reload fallback failed", exc_info=True)

    try:
        warnings = model_router.validate_assignments()
    except Exception:
        warnings = []

    activity = getattr(request.app.state, "activity_logger", None)
    if activity is not None:
        try:
            activity.log(
                category="llm",
                action="model_assignment_changed",
                summary=f"Model assignments updated (enabled={merged.get('enabled', False)})",
                details={
                    "enabled": merged.get("enabled", False),
                    "slots": merged.get("slots", {}),
                    "warning_count": len(warnings),
                },
                importance="medium",
            )
        except Exception:
            log.debug("put_assignments: activity log failed", exc_info=True)

    snap = model_router.assignments_snapshot()
    resolved: dict[str, Any] = {}
    for slot_name in snap.get("slots", {}):
        try:
            resolved[slot_name] = model_router.assigned_model_for(slot=slot_name)
        except Exception:
            resolved[slot_name] = None
    return {
        "ok": True, **snap, "resolved": resolved,
        "requirements": model_router.slot_requirements(), "warnings": warnings,
    }


@router.get("/routing")
async def get_routing(request: Request) -> dict:
    """The routing truth panel — where each tier resolves RIGHT NOW and why.

    Read-only. Serves the /llm RoutingPanel and ``agntspace model-routing
    show``. Per Rule 26: every knob carries its ``source`` (user overlay vs
    shipped default) and every tier carries the router's reason string, so
    the fast-tier→local rerouting is never invisible. ``tier_collapse``
    names tiers that resolve to the SAME model — escalation between them is
    a no-op the user should know about. ``catalog`` is the models.yaml
    freshness stamp (the staleness detector's own read + threshold).
    Bounded by domain (3 tiers) — no pagination.
    """
    model_router = getattr(request.app.state, "model_router", None)
    settings = getattr(request.app.state, "settings", None)
    skills_dir = getattr(settings, "skills_dir", None)
    if model_router is None:
        raise HTTPException(status_code=503, detail="Model router not available")
    # Cross-process freshness: an overlay edit (or deletion) made by another
    # process — or by hand — must reflect here within the ~5s mtime window,
    # or the panel reports the knob's SOURCE from disk while the VALUE comes
    # from a stale in-memory router (a mixed state that lies).
    try:
        model_router.maybe_hot_reload()
    except Exception:
        log.debug("get_routing: hot-reload check failed", exc_info=True)

    from agntspace.llm.deployment_mode import (
        deployment_mode_from_settings,
        read_routing_overrides,
    )

    overrides = read_routing_overrides(Path(skills_dir)) if skills_dir else {}
    routing_over = overrides.get("routing") or {}
    cost_over = overrides.get("cost_routing") or {}

    hybrid_tiers = sorted(getattr(model_router, "_cloud_use_local_for_tiers", frozenset()))
    knobs = {
        "cloud_use_local_for_tiers": {
            "value": hybrid_tiers,
            "source": "user" if "cloud_use_local_for_tiers" in routing_over else "default",
        },
        "honor_prefer_local": {
            "value": bool(getattr(model_router, "_honor_prefer_local", False)),
            "source": "user" if "honor_prefer_local" in routing_over else "default",
        },
        "cost_routing_enabled": {
            "value": bool(getattr(model_router, "_cost_routing_enabled", False)),
            "source": "user" if "enabled" in cost_over else "default",
        },
    }

    tiers: dict[str, Any] = {}
    for tier in ("reasoning", "capable", "fast"):
        try:
            tiers[tier] = model_router.explain(tier)
        except Exception:
            tiers[tier] = {"tier": tier, "model": "", "routed_to": "", "reason": "unavailable"}
    by_model: dict[str, list[str]] = {}
    for tier, info in tiers.items():
        model = str(info.get("model") or "")
        if model:
            by_model.setdefault(model, []).append(tier)
    tier_collapse = [
        {"model": model, "tiers": sorted(ts)}
        for model, ts in sorted(by_model.items())
        if len(ts) > 1
    ]

    llm_mode = getattr(getattr(settings, "llm", None), "mode", "cloud") if settings else "cloud"
    catalog: dict[str, Any] = {"refreshed": "", "age_days": None, "stale": None, "max_age_days": None}
    try:
        import yaml as _yaml

        from agntspace.automation.model_catalog_detector import (
            catalog_age_days,
            parse_catalog_refreshed,
        )
        models_path = Path(skills_dir) / "_meta" / "model-routing" / "config" / "models.yaml"
        models_cfg = _yaml.safe_load(models_path.read_text(encoding="utf-8")) if models_path.is_file() else {}
        refreshed = parse_catalog_refreshed(models_cfg if isinstance(models_cfg, dict) else {})
        age = catalog_age_days(refreshed)
        detector = getattr(request.app.state, "model_catalog_detector", None)
        max_age = int(detector.max_age_days) if detector is not None else None
        catalog = {
            "refreshed": refreshed,
            "age_days": age,
            # stale=None (honest "unknown"), never a guessed bool, when either
            # side of the comparison is missing.
            "stale": (age > max_age) if (age is not None and max_age is not None) else None,
            "max_age_days": max_age,
        }
    except Exception:
        log.debug("get_routing: catalog freshness read failed", exc_info=True)

    return {
        "mode": llm_mode,
        "deployment_mode": deployment_mode_from_settings(llm_mode, hybrid_tiers),
        "profile": getattr(model_router, "_profile", ""),
        "provider": getattr(model_router, "_provider", ""),
        "knobs": knobs,
        "tiers": tiers,
        "tier_collapse": tier_collapse,
        "local_reachable": bool(model_router._local_reachable_cached()) if hasattr(model_router, "_local_reachable_cached") else None,  # noqa: SLF001
        "catalog": catalog,
    }


@router.put("/routing")
async def put_routing(request: Request) -> dict:
    """Update the user's routing knobs — written to the vault-only overlay
    (never the meta-synced models.yaml), so the choice survives a restart.

    Body: any subset of ``cloud_use_local_for_tiers`` (list of tier names),
    ``honor_prefer_local`` (bool), ``cost_routing_enabled`` (bool). Returns
    the fresh GET shape. Rule 13: emits ``model_routing_changed``. Rule 24:
    surfaced by the /llm RoutingPanel; Rule 8: ``agntspace model-routing``.
    """
    model_router = getattr(request.app.state, "model_router", None)
    settings = getattr(request.app.state, "settings", None)
    skills_dir = getattr(settings, "skills_dir", None)
    if model_router is None or skills_dir is None:
        raise HTTPException(status_code=503, detail="Model router not available")

    try:
        body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Body must be JSON") from None
    if not isinstance(body, dict):
        raise HTTPException(status_code=400, detail="Body must be a JSON object")

    patch: dict[str, Any] = {}
    if "cloud_use_local_for_tiers" in body:
        tiers = body["cloud_use_local_for_tiers"]
        if not isinstance(tiers, list) or any(not isinstance(t, str) for t in tiers):
            raise HTTPException(status_code=400, detail="cloud_use_local_for_tiers must be a list of tier names")
        cleaned = [t.strip().lower() for t in tiers if t.strip()]
        unknown = [t for t in cleaned if t not in ("reasoning", "capable", "fast")]
        if unknown:
            raise HTTPException(status_code=400, detail=f"Unknown tier(s): {unknown}")
        patch.setdefault("routing", {})["cloud_use_local_for_tiers"] = cleaned
    if "honor_prefer_local" in body:
        patch.setdefault("routing", {})["honor_prefer_local"] = bool(body["honor_prefer_local"])
    if "cost_routing_enabled" in body:
        patch["cost_routing"] = {"enabled": bool(body["cost_routing_enabled"])}
    if not patch:
        raise HTTPException(status_code=400, detail="No recognized routing fields in body")

    from agntspace.llm.deployment_mode import write_routing_overrides

    if not write_routing_overrides(Path(skills_dir), patch):
        raise HTTPException(status_code=500, detail="Failed to write routing overlay")

    try:
        model_router._load(Path(skills_dir))  # noqa: SLF001 — immediate in-process reload; other processes follow via mtime hot-reload
    except Exception:
        log.warning("put_routing: router reload failed", exc_info=True)

    activity = getattr(request.app.state, "activity_logger", None)
    if activity is not None:
        try:
            activity.log(
                category="llm",
                action="model_routing_changed",
                summary="User changed model routing knobs",
                details={k: v for k, v in body.items() if k in ("cloud_use_local_for_tiers", "honor_prefer_local", "cost_routing_enabled")},
                importance="medium",
            )
        except Exception:
            log.debug("put_routing: activity log failed", exc_info=True)

    return await get_routing(request)


@router.get("/models/health")
async def get_models_health(request: Request, window_days: int = 7) -> dict:
    """Per-model outcome evidence over a trailing window — calls, cost,
    provider errors, fallback flips, junk-output events, zero-effect
    involvement. One shared aggregator (``llm.model_health``) serves this
    route, the ``model_status`` agent tool and the ModelHealthDetector, so
    the number the UI shows and the number the agent quotes can never
    disagree (Rule 25 shared-path). Exact counts are COUNT(*)/SUM; the
    zero-effect column is a correlation JOIN and is labeled involvement,
    not an exact per-model count (Rule 20). Read-only.
    """
    from agntspace.llm.model_health import build_model_health

    window_days = max(1, min(int(window_days), 90))
    db_read = getattr(request.app.state, "audit_db_read", None) or getattr(
        request.app.state, "audit_db", None
    )
    return await build_model_health(db_read, window_days=window_days)


_CAP_LEVELS = {"reliable", "patched", "unreliable", "unavailable", "unknown"}  # arch:deterministic — closed capability-level enum (matches capabilities.yaml vocabulary), validated-against not strategy
_OVERRIDABLE_CAPS = {"tool_calling", "vision", "json_mode"}  # arch:deterministic — capability-name technical identifiers, not strategy


@router.put("/capability-override")
async def put_capability_override(request: Request) -> dict:
    """H4 — let the user assert a capability for a model the matrix scored
    ``unknown`` (brand-new / custom / mis-detected models).

    Body: ``{"model": "provider/model", "tool_calling": "reliable", ...}``. Caps
    must be a known level (reliable/patched/unreliable/unavailable/unknown); an
    optional integer ``ctx_window`` is allowed. Persists to a SEPARATE
    ``capabilities-overrides.yaml`` (Rule 12 — strategy in YAML; never touches
    the shipped, commented capabilities.yaml), then hot-reloads the matrix so
    the gate stops refusing that model. Rule 24: surfaced by the assignments
    grid's "mark capable" affordance on an unknown-capability warning.
    """
    import os as _os

    import yaml

    model_router = getattr(request.app.state, "model_router", None)
    settings = getattr(request.app.state, "settings", None)
    skills_dir = getattr(settings, "skills_dir", None)
    if model_router is None or skills_dir is None:
        raise HTTPException(status_code=503, detail="Model router not available")
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Body must be JSON") from None
    if not isinstance(body, dict):
        raise HTTPException(status_code=400, detail="Body must be a JSON object")
    model = str(body.get("model") or "").strip()
    if not model:
        raise HTTPException(status_code=400, detail="'model' is required")

    caps: dict[str, Any] = {}
    for cap in _OVERRIDABLE_CAPS:
        if cap in body:
            level = str(body[cap]).strip().lower()
            if level not in _CAP_LEVELS:
                raise HTTPException(
                    status_code=400,
                    detail=f"'{cap}' must be one of {sorted(_CAP_LEVELS)}",
                )
            caps[cap] = level
    if "ctx_window" in body:
        try:
            caps["ctx_window"] = int(body["ctx_window"])
        except (TypeError, ValueError):
            raise HTTPException(status_code=400, detail="'ctx_window' must be an integer") from None
    if not caps:
        raise HTTPException(
            status_code=400,
            detail="Provide at least one of tool_calling / vision / json_mode / ctx_window",
        )

    path = Path(skills_dir) / "_meta" / "model-routing" / "config" / "capabilities-overrides.yaml"
    current: dict[str, Any] = {}
    try:
        if path.is_file():
            current = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except Exception:
        current = {}
    if not isinstance(current, dict):
        current = {}
    models_block = current.get("models")
    models_block = dict(models_block) if isinstance(models_block, dict) else {}
    existing = models_block.get(model)
    existing = dict(existing) if isinstance(existing, dict) else {}
    existing.update(caps)
    models_block[model] = existing
    current["models"] = models_block

    header = (
        "# User capability overrides (free-model H4). Deep-merged ON TOP of\n"
        "# capabilities.yaml — assert caps for models the matrix scored 'unknown'.\n"
    )
    try:
        text = header + yaml.safe_dump(current, sort_keys=False, allow_unicode=True)
        tmp = path.with_suffix(".yaml.tmp")
        tmp.write_text(text, encoding="utf-8")
        _os.replace(tmp, path)
    except Exception as e:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"Failed to write override: {e}") from e

    try:
        model_router._load(skills_dir)  # noqa: SLF001 — reload the matrix
    except Exception:
        log.warning("put_capability_override: router reload failed", exc_info=True)

    activity = getattr(request.app.state, "activity_logger", None)
    if activity is not None:
        try:
            activity.log(
                category="llm",
                action="capability_override_set",
                summary=f"Capability override for {model}: {caps}",
                details={"model": model, "caps": caps},
                importance="low",
            )
        except Exception:
            log.debug("put_capability_override: activity log failed", exc_info=True)

    return {
        "ok": True,
        "model": model,
        "caps": {
            "tool_calling": model_router.capability("tool_calling", model=model),
            "vision": model_router.capability("vision", model=model),
            "ctx_window": model_router.context_window(model=model),
        },
    }


@router.get("/default-chat-model")
async def get_default_chat_model(request: Request) -> dict:
    """Read the global default chat model (``[ui].default_chat_model``).

    Lowest-precedence chat pick: payload override > per-conversation pin > THIS
    global default > chat slot / configured model (see ``_resolve_turn_model``).
    ``""`` = unset. Rule 24: surfaced by the Settings -> LLM assignments page.
    """
    ss = getattr(request.app.state, "settings_service", None)
    value = ""
    if ss is not None:
        try:
            value = (ss.get_value("ui", "default_chat_model", "") or "").strip()
        except Exception:
            value = ""
    return {"model": value}


@router.put("/default-chat-model")
async def put_default_chat_model(request: Request) -> dict:
    """Set or clear the global default chat model (``[ui].default_chat_model``).

    Body ``{"model": "provider/model"}`` — a concrete model, a tier name, or
    ``""``/``"auto"``/null to CLEAR (fall back to the chat slot / configured
    model). Not a secret, so it lives in config.toml (Rule 7 only forbids
    secrets there). H6 privacy guard: a cloud model is rejected under contract
    ``privacy_mode=local`` (it'd route chat off-device). Rule 13: emits a
    ``default_chat_model_changed`` activity event. Rule 24: surfaced by the
    Settings -> LLM assignments page.
    """
    ss = getattr(request.app.state, "settings_service", None)
    if ss is None:
        raise HTTPException(status_code=503, detail="Settings service not available")
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Body must be JSON") from None
    if not isinstance(body, dict):
        raise HTTPException(status_code=400, detail="Body must be a JSON object")

    raw = body.get("model")
    value = raw.strip() if isinstance(raw, str) else ""
    clearing = not value or value.lower() == "auto"

    # H6 privacy guard — block a cloud default under local-only privacy.
    if not clearing:
        contract = getattr(request.app.state, "contract", None)
        privacy_local = False
        try:
            if contract is not None:
                privacy_local = getattr(contract.rules, "privacy_mode", "cloud") == "local"
        except Exception:
            privacy_local = False
        if privacy_local and _is_cloud_model(value):
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Privacy mode is local-only — '{value}' would route chat off-device. "
                    "Pick a local (ollama/…) model or clear the default."
                ),
            )

    try:
        ss.set_value("ui", "default_chat_model", "" if clearing else value)
    except Exception as e:  # noqa: BLE001 — clean 500, don't leak a traceback
        raise HTTPException(status_code=500, detail=f"Failed to save: {e}") from e

    activity = getattr(request.app.state, "activity_logger", None)
    if activity is not None:
        try:
            activity.log(
                category="llm",
                action="default_chat_model_changed",
                summary=(
                    "Default chat model cleared"
                    if clearing else f"Default chat model set to {value}"
                ),
                details={"model": "" if clearing else value},
                importance="medium",
            )
        except Exception:
            log.debug("put_default_chat_model: activity log failed", exc_info=True)

    return {"ok": True, "model": "" if clearing else value}
