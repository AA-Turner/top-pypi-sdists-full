"""Settings API: read/write config, manage credentials, factory reset."""

from __future__ import annotations

import contextlib
import logging

import httpx
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from agntspace.llm.ollama_discovery import OLLAMA_BASE as _CANONICAL_OLLAMA_BASE

log = logging.getLogger(__name__)

router = APIRouter(prefix="/settings", tags=["settings"])


class UpdateSectionRequest(BaseModel):
    values: dict


class LocaleRequest(BaseModel):
    locale: str


class CredentialRequest(BaseModel):
    service: str
    credentials: dict


# ---- Config ----


@router.get("")
async def get_settings(request: Request) -> dict:
    """Get all settings from config.toml."""
    svc = request.app.state.settings_service
    return svc.get_all()


@router.get("/locale")
async def get_locale() -> dict:
    """Get current backend locale."""
    from agntspace.infra.i18n import _CURRENT_LOCALE
    return {"locale": _CURRENT_LOCALE}


@router.put("/locale")
async def set_locale_endpoint(body: LocaleRequest) -> dict:
    """Set backend locale."""
    from agntspace.infra import i18n
    i18n.set_locale(body.locale)
    return {"locale": body.locale}


class TimezoneRequest(BaseModel):
    timezone: str


@router.get("/timezone")
async def get_timezone() -> dict:
    """Get current backend timezone (IANA name)."""
    from agntspace.infra.timezone import get_tz_name
    return {"timezone": get_tz_name()}


@router.put("/timezone")
async def set_timezone(request: Request, body: TimezoneRequest) -> dict:
    """Set backend timezone (IANA name like 'Europe/Stockholm').

    Persists to config.toml and reconfigures the runtime timezone.
    Empty string resets to auto-detect.
    """
    from agntspace.infra import timezone as tz_mod

    tz_name = body.timezone.strip()
    # Validate non-empty timezone names
    if tz_name:
        try:
            from zoneinfo import ZoneInfo
            ZoneInfo(tz_name)
        except Exception as exc:
            raise HTTPException(status_code=422, detail=f"Unknown timezone: {tz_name}") from exc

    # Persist to config.toml under [schedule]
    svc = request.app.state.settings_service
    svc.set_value("schedule", "timezone", tz_name)

    # Reconfigure runtime
    tz_mod.configure(tz_name)

    return {"timezone": tz_mod.get_tz_name()}


@router.get("/model-tiers")
async def get_model_tiers(request: Request) -> dict:
    """Get current local tier→model mappings + auto-pick suggestions.

    Response shape:
        {
          "reasoning": "<saved>",  # backward-compat top-level fields
          "capable":   "<saved>",
          "fast":      "<saved>",
          "tiers": {
            "reasoning": {value, auto_pick, auto_reason, is_auto, valid, warning},
            "capable":   {...},
            "fast":      {...},
          },
          "installed_chat_models": ["qwen2.5:14b", ...],   # filtered, no embeddings
          "ollama_reachable": bool
        }

    `valid=False` + a `warning` fires when the saved value is an embedding-only
    model (e.g. legacy bge-m3 in reasoning) — UI surfaces this as "Reset to auto".
    `is_auto=True` when the saved value matches the current auto-pick (the UI
    badges the slot accordingly).
    """
    from agntspace.llm.ollama_discovery import (
        _installed_models,
        auto_suggest_tiers,
        is_chat_capable,
    )

    model_router = getattr(request.app.state, "model_router", None)
    if model_router:
        local_data = model_router._profiles.get("local", {}).get("ollama", {})  # noqa: SLF001
        if not local_data:
            local_data = model_router.get_profile_summary()
        saved = {
            "reasoning": local_data.get("reasoning", ""),
            "capable":   local_data.get("capable", ""),
            "fast":      local_data.get("fast", ""),
        }
    else:
        saved = {"reasoning": "llama3:70b", "capable": "llama3:70b", "fast": "llama3"}

    installed = _installed_models()
    auto = auto_suggest_tiers(installed) if installed else {}
    chat_models = sorted(m["name"] for m in installed)

    tiers: dict[str, dict] = {}
    for tier in ("reasoning", "capable", "fast"):
        value = saved.get(tier, "")
        auto_pick = auto.get(tier, {}).get("model", "")
        auto_reason = auto.get(tier, {}).get("reason", "")
        chat_ok = is_chat_capable(value)
        warning = None
        if value and not chat_ok:
            warning = (
                f"'{value}' is an embedding-only model and cannot generate text. "
                "Reset this tier to a chat model."
            )
        tiers[tier] = {
            "value": value,
            "auto_pick": auto_pick,
            "auto_reason": auto_reason,
            "is_auto": bool(auto_pick) and value == auto_pick,
            "valid": chat_ok,
            "warning": warning,
        }

    return {
        **saved,  # back-compat top-level
        "tiers": tiers,
        "installed_chat_models": chat_models,
        "ollama_reachable": bool(installed),
    }


class TierMappingRequest(BaseModel):
    reasoning: str
    capable: str
    fast: str


@router.put("/model-tiers")
async def set_model_tiers(request: Request, body: TierMappingRequest) -> dict:
    """Update local tier→model mappings in models.yaml and hot-swap.

    Validates that each tier value is a chat-capable model — embedding-only
    models (bge-m3, nomic-embed-text, anything matching `_EXCLUDED_PATTERNS`)
    are rejected with 400 + a structured error naming the offending tier(s).
    Without this gate, a saved embedding model on a chat tier silently fails
    every dispatch ("Model not found" / nonsensical output) — the original
    bge-m3-in-reasoning bug.
    """
    from agntspace.llm.ollama_discovery import is_chat_capable

    settings = request.app.state.settings
    skills_dir = settings.skills_dir
    yaml_path = skills_dir / "_meta" / "model-routing" / "config" / "models.yaml"

    if not yaml_path.is_file():
        raise HTTPException(status_code=404, detail="models.yaml not found")

    invalid: list[dict[str, str]] = []
    for tier in ("reasoning", "capable", "fast"):
        value = (getattr(body, tier) or "").strip()
        if not value:
            invalid.append({"tier": tier, "model": "", "reason": "tier value is empty"})
            continue
        if not is_chat_capable(value):
            invalid.append({
                "tier": tier,
                "model": value,
                "reason": "embedding-only model (cannot generate text)",
            })
    if invalid:
        raise HTTPException(
            status_code=400,
            detail={
                "error": "invalid_tier_assignment",
                "message": "Embedding-only models cannot be assigned to chat tiers.",
                "invalid": invalid,
            },
        )

    try:
        # User tier picks are USER data: they land in the routing OVERLAY,
        # never in the meta-synced models.yaml (which the defaults sync
        # silently reverts to shipped on boot — the user-data-shipped-as-
        # default class). The router merges the overlay at load.
        from agntspace.llm.deployment_mode import write_routing_overrides

        ok = write_routing_overrides(skills_dir, {
            "profiles": {"local": {"ollama": {
                "reasoning": body.reasoning,
                "capable": body.capable,
                "fast": body.fast,
            }}},
        })
        if not ok:
            raise HTTPException(status_code=500, detail="Failed to write routing overlay")

        # Hot-reload the model router (full reload so the overlay merge runs).
        model_router = getattr(request.app.state, "model_router", None)
        if model_router:
            model_router._load(skills_dir)  # noqa: SLF001
            log.info("Model tiers updated: reasoning=%s, capable=%s, fast=%s",
                     body.reasoning, body.capable, body.fast)

        # Invalidate both llm_status caches so the dashboard reflects the
        # new tier_map on the next poll instead of waiting for either TTL.
        # The two caches serve /api/llm/status + /api/llm/local-stack and
        # both contain tier_map — both MUST drop on the same mutation.
        from agntspace.api.routes.llm_status import (
            invalidate_local_stack_cache,
            invalidate_probe_cache,
        )
        invalidate_local_stack_cache()
        invalidate_probe_cache()

        return {"ok": True}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)[:200]) from exc


# ---- Autostart (system service) ----


@router.get("/autostart")
async def get_autostart(request: Request) -> dict:
    """Return whether AgntSpace is registered to auto-start on boot.

    Merges actual OS-level daemon state with the user preference stored in
    config.toml under [system].autostart — so the UI can show 'enabled but not
    yet installed' or 'installed but disabled' states truthfully.
    """
    from agntspace.automation.daemon import daemon_status

    info = daemon_status()
    svc = request.app.state.settings_service
    enabled_pref = svc.get_value("system", "autostart", False)
    return {
        "platform": info["platform"],
        "method": info["method"],
        "installed": info["installed"],
        "running": info["running"],
        "enabled": bool(enabled_pref),
    }


@router.post("/autostart")
async def enable_autostart(request: Request) -> dict:
    """Register AgntSpace as a system service that auto-starts on boot.

    On Windows requires nssm; on Linux requires sudo permission to write the
    systemd unit. The installer surfaces a clear error message when a
    prerequisite is missing — we never silently swallow it.
    """
    import asyncio

    from agntspace.automation.daemon import daemon_status, install_daemon

    settings = request.app.state.settings
    host = getattr(settings, "host", "127.0.0.1")
    port = getattr(settings, "port", 8000)

    # Defense in depth (threat-model §5.2 sweep). NOT a bypass — the runtime
    # guard still refuses the bind when the daemon boots. But refusing at
    # INSTALL time is the difference between a clear, actionable message here
    # and a registered service that silently fails to start later, leaving the
    # user to work out why their autostart toggle did nothing. Every other
    # path that binds a socket already calls this; this one was missed because
    # it installs rather than binds.
    from agntspace.infra.bind import RemoteBindRefused, check_bind_host, remote_bind_allowed

    try:
        check_bind_host(host, allow_remote=remote_bind_allowed())
    except RemoteBindRefused as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    # start_after_install=False is load-bearing: starting the new service from
    # inside the live server triggers _try_reclaim_port in the child, which
    # kills this process mid-response. The browser sees a dropped connection
    # and renders a generic "request failed" — even though the service was
    # registered successfully. Register-only here; user restarts to hand off,
    # or it picks up on next boot.
    message = await asyncio.to_thread(
        install_daemon, host=host, port=port, start_after_install=False
    )
    info = daemon_status()

    # Persist the user's intent even when the OS-level install failed — so a
    # later attempt (after installing nssm, rerunning with sudo) can simply
    # retry without the user having to re-flip the toggle.
    svc = request.app.state.settings_service
    svc.set_value("system", "autostart", True)

    return {
        "message": message,
        "installed": info["installed"],
        "running": info["running"],
        "enabled": True,
        "platform": info["platform"],
        "method": info["method"],
    }


@router.delete("/autostart")
async def disable_autostart(request: Request) -> dict:
    """Remove the AgntSpace system service and clear the user preference."""
    from agntspace.automation.daemon import daemon_status, uninstall_daemon

    message = uninstall_daemon()
    info = daemon_status()

    svc = request.app.state.settings_service
    svc.set_value("system", "autostart", False)

    return {
        "message": message,
        "installed": info["installed"],
        "running": info["running"],
        "enabled": False,
        "platform": info["platform"],
        "method": info["method"],
    }


# ---- Process mode (Phase 2 of the process split, Session 2) ----
#
# The lifespan resolves the live process mode at boot via
# ``infra.process_mode.current_mode(settings.process_mode)``: env var
# ``AGNTSPACE_PROCESS_MODE`` wins, then the config.toml value, then
# default "singleton". These three routes let the user inspect the
# CURRENT live mode AND persist a new mode to config.toml for the next
# restart. A change does NOT take effect for the running process — that
# would require killing the process and re-exec'ing, which the daemon
# installer (Session 6) handles. Until then, "restart_required: true"
# is the honest signal in the response.
#
# Activity middleware classifies PUT as ``user / process_mode_set / high``
# because changing process_mode changes how the process boots — a
# deployment-shape decision, not a routine setting tweak.


class ProcessModeRequest(BaseModel):
    mode: str


_VALID_PROCESS_MODES: frozenset[str] = frozenset({"singleton", "web", "worker", "scheduler"})  # arch:deterministic — closed enum matches ProcessMode in infra/process_mode.py — strategy lives in skill substrate, this is the API-boundary validator


@router.get("/process-mode")
async def get_process_mode(request: Request) -> dict:
    """Return the current and configured process modes.

    - ``current`` is what THIS process is running as (the live mode,
      derived from env var or config at boot).
    - ``configured`` is what config.toml ``[system].process_mode`` says
      the next boot SHOULD run as.
    - ``effective_source`` tells the user WHERE the current mode came
      from (``env`` / ``config`` / ``default``) so a "huh, why am I in
      worker mode?" question has an answer.
    - ``restart_required`` is True when ``current != configured`` —
      the user persisted a new mode but the running process hasn't
      picked it up yet.
    """
    import os as _os

    mode_obj = getattr(request.app.state, "process_mode", None)
    current = mode_obj.value if mode_obj is not None else "singleton"

    svc = request.app.state.settings_service
    configured_raw = svc.get_value("system", "process_mode", "singleton")
    configured = str(configured_raw).strip().lower() or "singleton"
    if configured not in _VALID_PROCESS_MODES:
        # Unknown values fall through to singleton at boot
        # (infra/process_mode.resolve_mode) but the API should not echo
        # garbage back to the UI. Coerce defensively.
        configured = "singleton"

    env_value = _os.environ.get("AGNTSPACE_PROCESS_MODE", "").strip().lower()
    if env_value and env_value in _VALID_PROCESS_MODES:
        effective_source = "env"
    elif configured != "singleton":
        effective_source = "config"
    else:
        effective_source = "default"

    return {
        "current": current,
        "configured": configured,
        "effective_source": effective_source,
        "available_modes": sorted(_VALID_PROCESS_MODES),
        "restart_required": current != configured,
    }


@router.put("/process-mode")
async def set_process_mode(request: Request, body: ProcessModeRequest) -> dict:
    """Persist a new process mode to config.toml.

    Validates ``body.mode`` against the closed enum
    {singleton, web, worker, scheduler}. Writes to
    ``[system].process_mode`` via ``SettingsService.set_value``. Does
    NOT restart the running process — the caller (CLI / UI) decides
    when to bounce. Returns the new state including
    ``restart_required: true`` so the caller can surface the next
    step to the user.
    """
    new_mode = body.mode.strip().lower()
    if new_mode not in _VALID_PROCESS_MODES:
        raise HTTPException(
            status_code=400,
            detail={
                "error": "invalid_mode",
                "message": (
                    f"process_mode must be one of "
                    f"{sorted(_VALID_PROCESS_MODES)!r}; got {body.mode!r}"
                ),
                "available_modes": sorted(_VALID_PROCESS_MODES),
            },
        )

    svc = request.app.state.settings_service
    try:
        svc.set_value("system", "process_mode", new_mode)
    except Exception as exc:
        log.exception("Failed to persist process_mode to config.toml")
        raise HTTPException(status_code=500, detail=str(exc)[:200]) from exc

    mode_obj = getattr(request.app.state, "process_mode", None)
    current = mode_obj.value if mode_obj is not None else "singleton"

    log.info(
        "Process mode persisted: %s → %s (current process still %s; "
        "restart required to take effect)",
        current, new_mode, current,
    )

    return {
        "ok": True,
        "current": current,
        "configured": new_mode,
        "restart_required": current != new_mode,
        "message": (
            "Process mode persisted to config.toml. "
            "Restart the server (or run "
            f"`agntspace {new_mode}` to launch the new mode) for the "
            "change to take effect."
            if current != new_mode
            else "Process mode unchanged (already in this mode)."
        ),
    }


@router.delete("/process-mode")
async def reset_process_mode(request: Request) -> dict:
    """Reset config.toml ``[system].process_mode`` back to ``singleton``.

    Equivalent to ``PUT {"mode": "singleton"}`` but expresses user
    intent more clearly: "I want the default deployment shape, no
    custom mode persisted".
    """
    svc = request.app.state.settings_service
    try:
        svc.set_value("system", "process_mode", "singleton")
    except Exception as exc:
        log.exception("Failed to reset process_mode in config.toml")
        raise HTTPException(status_code=500, detail=str(exc)[:200]) from exc

    mode_obj = getattr(request.app.state, "process_mode", None)
    current = mode_obj.value if mode_obj is not None else "singleton"

    return {
        "ok": True,
        "current": current,
        "configured": "singleton",
        "restart_required": current != "singleton",
    }


# ---- Watcher (inbox auto-ingestion pause/resume) ----


class WatcherToggleRequest(BaseModel):
    paused: bool


@router.get("/watcher")
async def get_watcher_state(request: Request) -> dict:
    """Return whether automatic inbox ingestion is currently paused.

    Reads ``[watcher].paused`` from config.toml and merges with the live
    watcher status (running, last_cycle_*) so the UI can render an honest
    "running" / "paused" / "not_wired" state.
    """
    svc = request.app.state.settings_service
    paused = bool(svc.get_value("watcher", "paused", False))
    watcher = getattr(request.app.state, "raw_watcher", None)
    if watcher is None:
        return {
            "paused": paused,
            "running": False,
            "wired": False,
        }
    status = watcher.get_status()
    return {
        "paused": paused,
        "running": bool(status.get("running")),
        "wired": True,
        "interval_seconds": status.get("interval_seconds"),
        "last_cycle_at": status.get("last_cycle_at"),
        "last_cycle_seconds_ago": status.get("last_cycle_seconds_ago"),
        "last_cycle_ingested": status.get("last_cycle_ingested"),
        "cycle_count": status.get("cycle_count"),
    }


@router.put("/watcher")
async def set_watcher_state(request: Request, body: WatcherToggleRequest) -> dict:
    """Pause or resume automatic inbox ingestion.

    Writes ``[watcher].paused`` to config.toml so the choice survives restarts.
    The watcher reads the flag on every loop tick + on every ``check_and_ingest``
    entry, so the change takes effect immediately without restarting the server.
    """
    svc = request.app.state.settings_service
    svc.set_value("watcher", "paused", bool(body.paused))
    watcher = getattr(request.app.state, "raw_watcher", None)
    running = False
    if watcher is not None:
        try:
            running = bool(watcher.get_status().get("running"))
        except Exception:
            pass
    return {
        "paused": bool(body.paused),
        "running": running,
        "message": (
            "Inbox ingestion paused. Drop files anywhere — they will be picked up when you resume."
            if body.paused
            else "Inbox ingestion resumed. Pending files will be processed on the next cycle."
        ),
    }


# ---- Developer tools (2026-12-12) ----


class DeveloperToolsToggleRequest(BaseModel):
    enabled: bool


def _developer_tools_state(request: Request) -> dict:
    svc = getattr(request.app.state, "settings_service", None)
    enabled = bool(svc.get_value("developer", "tools_enabled", False)) if svc else False
    return {"enabled": enabled}


@router.get("/developer-tools")
async def get_developer_tools(request: Request) -> dict:
    """Whether the controls for people working on AgntSpace itself are shown.

    Today that is one control: "Copy prompt for coding agent" beside every
    ``code`` remedy. Off by default, because a ``code`` remedy is a change to
    AgntSpace, which only someone with its source can make."""
    return _developer_tools_state(request)


@router.put("/developer-tools")
async def set_developer_tools(request: Request, body: DeveloperToolsToggleRequest) -> dict:
    """Show or hide the developer controls. Writes ``[developer].tools_enabled``
    to config.toml; it changes what the pages render and nothing else."""
    svc = getattr(request.app.state, "settings_service", None)
    if svc is None:
        raise HTTPException(status_code=503, detail="Settings service not wired")
    svc.set_value("developer", "tools_enabled", bool(body.enabled))
    return _developer_tools_state(request)


# ---- Keep awake (bots B6, 2026-09-07) ----


class KeepAwakeToggleRequest(BaseModel):
    enabled: bool


@router.put("/keep-awake")
async def set_keep_awake(request: Request, body: KeepAwakeToggleRequest) -> dict:
    """Hold this computer awake while an agent is working — or not.

    Writes ``[computer].keep_awake`` to config.toml; every process's engine
    consults the flag on its next tick, so the change reaches the
    scheduler and the worker without a restart. What it cannot do is keep
    a closed lid awake — that stays the operating system's decision."""
    svc = request.app.state.settings_service
    svc.set_value("computer", "keep_awake", bool(body.enabled))
    engine = getattr(request.app.state, "keep_awake", None)
    status = None
    if engine is not None:
        try:
            engine.set_enabled(bool(body.enabled))
            status = engine.status()
        except Exception:  # noqa: BLE001
            status = None
    return {
        "enabled": bool(body.enabled),
        "keep_awake": status,
        "message": (
            "While an agent is working, this computer will not doze off. A closed lid is still the operating system's call."
            if body.enabled
            else "This computer may doze off while an agent is working; scheduled runs it sleeps through are caught up or reported."
        ),
    }


# ---- Voice realtime (cloud speech-to-speech opt-in) ----


class VoiceRealtimeToggleRequest(BaseModel):
    enabled: bool


def _voice_realtime_state(request: Request) -> dict:
    """Resolve the effective realtime voice state for the GET + PUT responses.

    Combines the persistent opt-in (config.toml ``[voice].realtime_enabled``),
    the voice.yaml strategy block, and whether an OpenAI key is on file — so the
    UI can render an honest toggle that explains what's still missing.
    """
    from agntspace.api.websocket.voice_realtime import (  # noqa: PLC0415
        _resolve_openai_key,
        resolve_enabled_override,
        resolve_realtime_config,
    )

    skills = getattr(request.app.state, "skills", None)
    credential_store = getattr(request.app.state, "credential_store", None)
    settings_service = getattr(request.app.state, "settings_service", None)
    override = resolve_enabled_override(settings_service)
    cfg = resolve_realtime_config(skills, enabled_override=override)
    has_key = bool(_resolve_openai_key(credential_store))
    if cfg.enabled and has_key:
        engine, reason = "realtime", "ok"
    elif cfg.enabled and not has_key:
        engine, reason = "cascade", "no_openai_key"
    else:
        engine, reason = "cascade", "realtime_disabled"
    return {
        "enabled": cfg.enabled,
        # None until the user has ever flipped it; UI shows the YAML default then.
        "override_set": override is not None,
        "has_openai_key": has_key,
        "engine": engine,
        "reason": reason,
        "model": cfg.model,
        "voice": cfg.voice,
    }


@router.get("/voice-realtime")
async def get_voice_realtime(request: Request) -> dict:
    """Current cloud speech-to-speech (OpenAI Realtime) state for the Settings
    toggle. Pure read — never advances any session."""
    return _voice_realtime_state(request)


@router.put("/voice-realtime")
async def set_voice_realtime(request: Request, body: VoiceRealtimeToggleRequest) -> dict:
    """Enable/disable the cloud realtime voice path.

    Writes ``[voice].realtime_enabled`` to config.toml — durable across reboots
    and NOT touched by the defaults sync (voice.yaml lives under ``_meta/`` and
    is overwritten each boot, so the enable flip can't persist there). The
    OpenAI key still lives encrypted in the CredentialStore (Rule 7); flipping
    this on without a key leaves the cosmic orb on the cascade with a clear
    ``reason``. Takes effect on the next orb session — no restart needed.
    """
    svc = getattr(request.app.state, "settings_service", None)
    if svc is None:
        raise HTTPException(status_code=503, detail="Settings service not wired")
    svc.set_value("voice", "realtime_enabled", bool(body.enabled))
    state = _voice_realtime_state(request)
    if body.enabled and not state["has_openai_key"]:
        state["message"] = (
            "Realtime voice enabled — but no OpenAI key is on file. Add one in "
            "Settings → LLM (stored encrypted) for the cloud voice path. Until "
            "then the orb stays on the private local cascade."
        )
    elif body.enabled:
        state["message"] = (
            "Cloud realtime voice enabled. Your mic audio now goes to OpenAI for "
            "~700ms voice-to-voice. Reopen the dashboard orb to use it."
        )
    else:
        state["message"] = "Cloud realtime voice disabled — the orb stays on the private local cascade."
    return state


# ---- Pipeline freeze (global stop on ALL ingestion paths) ----


class PipelineFreezeRequest(BaseModel):
    frozen: bool


@router.get("/pipeline-freeze")
async def get_pipeline_freeze(request: Request) -> dict:
    """Return whether ALL ingestion paths are currently frozen.

    Distinct from the watcher pause: pause only stops the watcher's auto-scan
    loop, while freeze gates EVERY entry to ``KnowledgeBaseService.ingest()``
    — work queue retries, agent tools, drag-drop, plugin imports, the lot.
    Reads ``[pipeline].frozen`` from config.toml on every call so the choice
    survives restarts and can be flipped from the UI without restarting.
    """
    svc = request.app.state.settings_service
    frozen = bool(svc.get_value("pipeline", "frozen", False))
    return {"frozen": frozen}


@router.put("/pipeline-freeze")
async def set_pipeline_freeze(request: Request, body: PipelineFreezeRequest) -> dict:
    """Freeze or thaw the entire ingestion pipeline.

    When frozen:
      * ``kb.ingest()`` raises ``IngestFrozenError`` immediately on entry —
        no scopes opened, no locks taken, no LLM calls.
      * Work queue ingest jobs catch the error, log a deferred-completed
        marker, and re-enqueue (deduplicated) for when freeze lifts.
      * The /api/pipeline/queued/ingest-now endpoint returns 423 Locked.
      * Plugin-driven ingest (OneNote etc.) sees the same gate.
    When thawed: queued retries process on the next work-queue tick.
    """
    svc = request.app.state.settings_service
    svc.set_value("pipeline", "frozen", bool(body.frozen))
    return {
        "frozen": bool(body.frozen),
        "message": (
            "Ingestion pipeline FROZEN. Every path (watcher, work queue, agent tools, "
            "drag-drop, plugins) is now blocked. Pending files queue up; nothing leaves "
            "the inbox until you thaw."
            if body.frozen
            else "Ingestion pipeline thawed. Work queue retries will resume on the next tick."
        ),
    }


# ---- Research providers (Perplexity) ----


class PerplexityConfigRequest(BaseModel):
    """Body shape for ``PUT /api/settings/perplexity``.

    All fields optional. Missing fields leave the existing value untouched
    (so a UI can update only the API key without re-sending the model).

    ``api_key`` is optional and write-only — when present it persists to the
    encrypted credential store; when absent the existing key is preserved.
    Pass an empty string explicitly to clear the key.
    """

    api_key: str | None = None
    default_model: str | None = None
    enabled: bool | None = None


@router.get("/perplexity")
async def get_perplexity_settings(request: Request) -> dict:
    """Read Perplexity research-provider configuration.

    Returns ``{configured, default_model, enabled, key_preview, models}``.

    - ``configured`` (bool) — true iff an API key is in the encrypted store.
    - ``key_preview`` — first-4 + last-4 of the key, never the full string.
      Empty when not configured.
    - ``default_model`` — current default tier. Sourced from the encrypted
      store first, falls back to YAML.
    - ``enabled`` — master kill switch. Same precedence (store → YAML).
    - ``models`` — the three valid tiers, for UI rendering.
    """
    from agntspace.infra.credentials import load_perplexity_credentials
    from agntspace.integrations.perplexity import (
        ALL_MODELS,
        MODEL_DEEP,
        MODEL_FAST,
        MODEL_REASONING,
    )

    creds = load_perplexity_credentials(
        credential_store=request.app.state.credential_store,
        settings_service=request.app.state.settings_service,
    )
    api_key = (creds.get("api_key") or "").strip() if isinstance(creds, dict) else ""

    # Pull defaults from the YAML so the UI has somewhere to render.
    yaml_defaults: dict = {}
    skill_loader = getattr(request.app.state, "skills", None)
    if skill_loader is not None:
        try:
            yaml_defaults = skill_loader.load_skill_config_file(
                "research-perplexity", "perplexity.yaml",
            ) or {}
        except Exception:
            yaml_defaults = {}

    default_model = (
        creds.get("default_model")
        if isinstance(creds, dict) and creds.get("default_model")
        else yaml_defaults.get("default_model", "fast")
    )
    enabled = (
        creds.get("enabled")
        if isinstance(creds, dict) and "enabled" in creds
        else yaml_defaults.get("enabled", True)
    )

    key_preview = ""
    if api_key:
        if len(api_key) <= 8:
            key_preview = "*" * len(api_key)
        else:
            key_preview = f"{api_key[:4]}…{api_key[-4:]}"

    return {
        "configured": bool(api_key),
        "key_preview": key_preview,
        "default_model": default_model,
        "enabled": bool(enabled),
        "models": {
            "fast": MODEL_FAST,
            "reasoning": MODEL_REASONING,
            "deep": MODEL_DEEP,
            "all": list(ALL_MODELS),
        },
    }


@router.put("/perplexity")
async def update_perplexity_settings(request: Request, body: PerplexityConfigRequest) -> dict:
    """Update Perplexity research-provider configuration.

    The API key (when present) is persisted via the encrypted credential
    store. Empty-string ``api_key`` explicitly CLEARS the key. ``None``
    leaves the existing key untouched.

    ``default_model`` accepts either the tier alias (``fast`` / ``reasoning``
    / ``deep``) or the vendor model ID. The tier alias is normalized to the
    vendor ID before persisting.
    """
    from agntspace.infra.credentials import (
        clear_perplexity_credentials,
        load_perplexity_credentials,
        save_perplexity_credentials,
    )
    from agntspace.integrations.perplexity import (
        ALL_MODELS,
        MODEL_DEEP,
        MODEL_FAST,
        MODEL_REASONING,
        PerplexityClient,
    )

    cred_store = request.app.state.credential_store
    settings_service = request.app.state.settings_service

    existing = load_perplexity_credentials(
        credential_store=cred_store,
        settings_service=settings_service,
    )
    creds = dict(existing) if isinstance(existing, dict) else {}

    # API key — None means leave alone, "" means clear, anything else is the new key.
    if body.api_key is not None:
        api_key = body.api_key.strip()
        if not api_key:
            clear_perplexity_credentials(
                credential_store=cred_store,
                settings_service=settings_service,
            )
            creds.pop("api_key", None)
        else:
            creds["api_key"] = api_key

    # Default model — accept tier alias OR vendor id.
    if body.default_model is not None:
        alias_map = {
            "fast": MODEL_FAST,
            "reasoning": MODEL_REASONING,
            "deep": MODEL_DEEP,
        }
        chosen = body.default_model.strip()
        if chosen in alias_map:
            chosen = alias_map[chosen]
        if chosen and chosen not in ALL_MODELS:
            raise HTTPException(
                status_code=400,
                detail=f"default_model must be one of {sorted({*alias_map.keys(), *ALL_MODELS})}",
            )
        if chosen:
            creds["default_model"] = chosen

    if body.enabled is not None:
        creds["enabled"] = bool(body.enabled)

    # Save back to the encrypted store (skip the save when there's nothing to
    # persist — i.e. the user cleared the key AND no other settings changed).
    if creds:
        save_perplexity_credentials(
            creds,
            credential_store=cred_store,
            settings_service=settings_service,
        )

    # Hot-swap the live client so subsequent calls use the new key. The
    # previous client (if any) gets gracefully closed in the background.
    # Also propagate to the live ToolExecutor so research_topic picks up
    # the new key without a server restart (S2 wiring).
    api_key = creds.get("api_key") if isinstance(creds, dict) else None
    if api_key:
        new_client = PerplexityClient(api_key=str(api_key))
        old_client = getattr(request.app.state, "perplexity_client", None)
        request.app.state.perplexity_client = new_client
        tool_executor = getattr(request.app.state, "tool_executor", None)
        if tool_executor is not None:
            tool_executor._perplexity_client = new_client  # noqa: SLF001
        if old_client is not None:
            try:
                await old_client.aclose()
            except Exception:
                pass
    else:
        old_client = getattr(request.app.state, "perplexity_client", None)
        request.app.state.perplexity_client = None
        tool_executor = getattr(request.app.state, "tool_executor", None)
        if tool_executor is not None:
            tool_executor._perplexity_client = None  # noqa: SLF001
        if old_client is not None:
            try:
                await old_client.aclose()
            except Exception:
                pass

    # Return the same shape as GET so the UI can replace its state in place.
    return await get_perplexity_settings(request)


# ── TypeSafe AI (Jev) — the typed-decision provider (2026-09-21) ──────────
#
# Declared ABOVE the `/{section}` catch-alls below: FastAPI matches in
# declaration order, so a `/typesafe` route placed after them would be served
# as a generic config section and never reach these handlers.

# The key test sends THIS and nothing else — a fixed synthetic sentence, no
# user data — so "does my key work?" can never leak a vault fact to a third
# party.
_TYPESAFE_TEST_STATE = "Water boils at 100 degrees Celsius at sea level."


class TypeSafeConfigRequest(BaseModel):
    """Body for ``PUT /api/settings/typesafe``.

    ``api_key``: None = leave alone, "" = clear, anything else = the new key.
    ``data_tier``: which class of content typed decisions may send (one of the
    policy's tiers). ``enable_sites`` / ``disable_sites``: per-site switches by
    site name. Every field is optional; only what is given changes.
    ``site_modes`` / ``site_data_tiers`` override only the named sites;
    null removes an override and restores inheritance. The global tier stays put.
    """

    api_key: str | None = None
    data_tier: str | None = None
    enable_sites: list[str] | None = None
    disable_sites: list[str] | None = None
    site_modes: dict[str, str | None] | None = None
    site_data_tiers: dict[str, str | None] | None = None
    jev_enabled: bool | None = None
    jev_scope: str | None = None
    jev_own_machine_only: bool | None = None
    jev_min_confidence: float | None = None
    failover_enabled: bool | None = None
    failover_target_ids: list[str] | None = None
    failover_max_attempts: int | None = None
    failover_cooldown_seconds: int | None = None


def _typesafe_key_preview(api_key: str) -> str:
    if not api_key:
        return ""
    if len(api_key) <= 8:
        return "*" * len(api_key)
    return f"{api_key[:4]}…{api_key[-4:]}"


def _decision_router(request: Request):  # noqa: ANN202
    """The process-wide router (main.py), or a bare one for a test app with
    no policy — status then shows no sites rather than inventing any."""
    router = getattr(request.app.state, "decision_router", None)
    if router is None:
        from agntspace.llm.decision_router import DecisionRouter

        router = DecisionRouter(
            credential_store=getattr(request.app.state, "credential_store", None),
            settings_service=getattr(request.app.state, "settings_service", None),
        )
    return router


@router.get("/typesafe")
async def get_typesafe_settings(request: Request, window_days: int = 7) -> dict:
    """The key (preview, never the key itself) plus the typed-decision policy
    as the owner sees it: the data tier, the tiers to choose from, and every
    site with its data class, mode, switch, TRUE call/failure counts over
    ``window_days`` (Rule 20) and its last failure explained (Rule 26)."""
    from agntspace.infra.credentials import load_typesafe_credentials
    from agntspace.llm.typesafe_provider import DEFAULT_MODEL

    creds = load_typesafe_credentials(
        credential_store=getattr(request.app.state, "credential_store", None),
    )
    api_key = str(creds.get("api_key") or "").strip()
    out = {
        "configured": bool(api_key),
        "key_preview": _typesafe_key_preview(api_key),
        "model": str(creds.get("model") or DEFAULT_MODEL),
    }
    status = await _decision_router(request).status_with_counts(window_days=max(1, min(int(window_days), 90)))
    for key in ("data_tier", "tiers", "disabled_sites", "sites", "window_days"):
        out[key] = status.get(key)
    from agntspace.llm.jev_selection import model_choice_policy_status

    out["model_choice"] = model_choice_policy_status(
        getattr(request.app.state, "settings_service", None)
    )
    return out


@router.put("/typesafe")
async def put_typesafe_settings(request: Request, body: TypeSafeConfigRequest) -> dict:
    """Save or clear the TypeSafe key in the encrypted store (Rule 7); set
    the data tier; switch sites on or off (config.toml, never the key store).

    A tier or site change is privacy-relevant, so the route emits its own
    high-importance event naming the change and marks it recorded so the
    middleware's generic row does not double it.
    """
    from agntspace.infra.credentials import (
        clear_typesafe_credentials,
        load_typesafe_credentials,
        save_typesafe_credentials,
    )
    from agntspace.llm.decision_router import UndeclaredSiteError

    store = getattr(request.app.state, "credential_store", None)
    if store is None:
        raise HTTPException(503, "The encrypted credential store is not available.")
    if body.api_key is not None:
        api_key = body.api_key.strip()
        if not api_key:
            clear_typesafe_credentials(credential_store=store)
        else:
            creds = load_typesafe_credentials(credential_store=store)
            creds["api_key"] = api_key
            save_typesafe_credentials(creds, credential_store=store)

    changed: dict = {}
    model_choice_values = {
        key: value
        for key, value in {
            "jev_enabled": body.jev_enabled,
            "jev_scope": body.jev_scope,
            "jev_own_machine_only": body.jev_own_machine_only,
            "jev_min_confidence": body.jev_min_confidence,
            "failover_enabled": body.failover_enabled,
            "failover_target_ids": body.failover_target_ids,
            "failover_max_attempts": body.failover_max_attempts,
            "failover_cooldown_seconds": body.failover_cooldown_seconds,
        }.items()
        if value is not None
    }
    if model_choice_values:
        from agntspace.llm.jev_selection import (
            JEV_SCOPES,
            MAX_FAILOVER_ATTEMPTS,
            MAX_FAILOVER_COOLDOWN_SECONDS,
            MODEL_CHOICE_CONFIG_SECTION,
        )

        settings_service = getattr(request.app.state, "settings_service", None)
        if settings_service is None:
            raise HTTPException(503, "The settings store is not available, so model-choice policy cannot be changed.")
        if body.jev_scope is not None and body.jev_scope not in JEV_SCOPES:
            raise HTTPException(400, f"unknown Jev scope {body.jev_scope!r}")
        if body.jev_min_confidence is not None and not 0.5 <= body.jev_min_confidence <= 1.0:
            raise HTTPException(400, "Jev minimum confidence must be between 0.5 and 1.0")
        if body.failover_max_attempts is not None and not 1 <= body.failover_max_attempts <= MAX_FAILOVER_ATTEMPTS:
            raise HTTPException(400, f"failover attempts must be between 1 and {MAX_FAILOVER_ATTEMPTS}")
        if body.failover_cooldown_seconds is not None and not 0 <= body.failover_cooldown_seconds <= MAX_FAILOVER_COOLDOWN_SECONDS:
            raise HTTPException(400, f"failover cooldown must be between 0 and {MAX_FAILOVER_COOLDOWN_SECONDS} seconds")
        if body.failover_target_ids is not None:
            cleaned = list(dict.fromkeys(value.strip() for value in body.failover_target_ids if value.strip()))
            if len(cleaned) != len(body.failover_target_ids):
                raise HTTPException(400, "failover target IDs must be non-empty and unique")
            model_choice_values["failover_target_ids"] = cleaned
    if (body.data_tier is not None or body.enable_sites or body.disable_sites
            or body.site_modes or body.site_data_tiers):
        router_ = _decision_router(request)
        if getattr(request.app.state, "settings_service", None) is None:
            raise HTTPException(503, "The settings store is not available, so the typed-decision policy cannot be changed.")
        # Validate the entire policy request before changing any privacy gate.
        try:
            if body.data_tier is not None and body.data_tier not in {t["id"] for t in router_.tiers()}:
                raise ValueError(f"unknown data tier {body.data_tier!r}")
            for site in (body.enable_sites or []) + (body.disable_sites or []):
                router_.site(site)
            for kind, values in (("mode", body.site_modes), ("data_tier", body.site_data_tiers)):
                for site, value in (values or {}).items():
                    router_.validate_site_override(site, kind=kind, value=value)
        except UndeclaredSiteError as exc:
            raise HTTPException(404, str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc
    if model_choice_values:
        settings_service.update_section(MODEL_CHOICE_CONFIG_SECTION, model_choice_values)
        changed["model_choice"] = model_choice_values
    if (body.data_tier is not None or body.enable_sites or body.disable_sites
            or body.site_modes or body.site_data_tiers):
        if body.data_tier is not None:
            try:
                changed["data_tier"] = router_.set_data_tier(body.data_tier)
            except ValueError as exc:
                raise HTTPException(400, str(exc)) from exc
        for site, enabled in [(s, True) for s in (body.enable_sites or [])] + [(s, False) for s in (body.disable_sites or [])]:
            try:
                router_.set_site_enabled(site, enabled)
            except UndeclaredSiteError as exc:
                raise HTTPException(404, str(exc)) from exc
            changed.setdefault("sites", {})[site] = "enabled" if enabled else "disabled"
        for kind, values in (("mode", body.site_modes), ("data_tier", body.site_data_tiers)):
            for site, value in (values or {}).items():
                router_.set_site_override(site, kind=kind, value=value)
                changed.setdefault("site_" + kind, {})[site] = value
    if changed:
        activity = getattr(request.app.state, "activity_logger", None)
        if activity is not None:
            with contextlib.suppress(Exception):
                parts = []
                if "data_tier" in changed:
                    parts.append(f"data tier → {changed['data_tier']}")
                for site, state in (changed.get("sites") or {}).items():
                    parts.append(f"{site} {state}")
                for kind in ("mode", "data_tier"):
                    for site, value in (changed.get("site_" + kind) or {}).items():
                        parts.append(f"{site} {kind} → {value if value is not None else 'inherited'}")
                if "model_choice" in changed:
                    parts.append("model choice policy updated")
                activity.log(
                    category="user",
                    action="typed_decisions_policy_changed",
                    summary="User changed what typed decisions may send: " + "; ".join(parts),
                    importance="high",
                    details=changed,
                )
                request.state.activity_recorded = True
    return await get_typesafe_settings(request)


@router.post("/typesafe/test")
async def test_typesafe_key(request: Request) -> dict:
    """Ask Jev one yes/no and one choice question about a fixed sentence.

    Body (optional): ``{api_key?}`` tests a typed-but-unsaved key without
    persisting it, like ``POST /api/llm/cloud/test``. Otherwise the saved
    key is used. Never raises for a vendor failure: it answers
    ``{ok: false, reason, error}`` with the interface's specific reason, so
    the card can say WHICH thing went wrong (Rule 26).
    """
    from agntspace.infra.credentials import load_typesafe_credentials
    from agntspace.llm.decisions import DecisionError, DecisionQuestion
    from agntspace.llm.typesafe_provider import DEFAULT_MODEL, TypeSafeProvider

    try:
        payload = await request.json()
    except Exception:
        payload = {}
    if not isinstance(payload, dict):
        payload = {}

    api_key = str(payload.get("api_key") or "").strip()
    key_source = "request" if api_key else None
    creds = load_typesafe_credentials(
        credential_store=getattr(request.app.state, "credential_store", None),
    )
    if not api_key:
        api_key = str(creds.get("api_key") or "").strip()
        key_source = "credential_store" if api_key else None
    model = str(creds.get("model") or DEFAULT_MODEL)
    if not api_key:
        return {
            "ok": False, "reason": "not_configured", "key_source": None, "model": model,
            "error": "No TypeSafe key saved yet. Paste it in Settings → LLM → Typed decisions.",
        }

    questions = {
        "is_true": DecisionQuestion(type="noul", instructions="Is this statement true?"),
        "topic": DecisionQuestion(
            type="choice",
            instructions="What is this statement about?",
            criteria={
                "physics": "A physical fact about matter or energy",
                "cooking": "A recipe or a way of preparing food",
                "finance": "Money, prices or payments",
            },
        ),
    }
    try:
        provider = TypeSafeProvider(api_key, model=model, timeout=20.0, max_retries=2)
        result = await provider.decide(_TYPESAFE_TEST_STATE, questions)
    except DecisionError as exc:
        # ONE explanation source (Rule 26): the remediation catalog's
        # `typed_decision:*` rules, through the router, so this card and the
        # per-site "last failure" on the same page cannot word one failure
        # two ways.
        explanation = _decision_router(request).explain_failure(exc.reason, exc.detail)
        return {
            "ok": False, "reason": exc.reason, "key_source": key_source, "model": model,
            "error": explanation.get("cause") or str(exc), "detail": exc.detail,
            "remedies": explanation.get("remedies", []),
        }

    is_true = result.answers["is_true"]
    topic = result.answers["topic"]
    return {
        "ok": True,
        "key_source": key_source,
        "model": result.model,
        "latency_ms": result.latency_ms,
        "input_tokens": result.input_tokens,
        "state": _TYPESAFE_TEST_STATE,
        "answers": {
            "is_true": {"probability": is_true.probability},
            "topic": {
                "choice": topic.choice,
                "confidence": topic.confidence,
                "probabilities": topic.probabilities,
            },
        },
    }


@router.get("/{section}")
async def get_section(request: Request, section: str) -> dict:
    """Get a config section.

    For ``llm`` specifically, augments the response with a derived
    ``deployment_mode`` field (pure_cloud / hybrid / pure_local) so the
    Settings UI can render the 3-pill picker without a second API call.
    """
    svc = request.app.state.settings_service
    result = svc.get_section(section)
    if section == "llm":
        from agntspace.llm.deployment_mode import (
            deployment_mode_from_settings,
            read_routing_tiers,
        )
        settings = request.app.state.settings
        skills_dir = getattr(settings, "skills_dir", None)
        tiers = read_routing_tiers(skills_dir) if skills_dir else []
        result = dict(result)  # don't mutate the cached dict
        result["deployment_mode"] = deployment_mode_from_settings(
            result.get("mode", "cloud"), tiers,
        )
        result["routing_tiers"] = tiers
    return result


@router.put("/{section}")
async def update_section(request: Request, section: str, body: UpdateSectionRequest) -> dict:
    """Update a config section.

    For ``llm``, accepts an optional ``deployment_mode`` field. When present,
    the handler updates BOTH the underlying ``mode`` and writes the routing
    tier list to models.yaml. Other LLM fields (provider, model, profile)
    pass through unchanged. ``deployment_mode`` is stripped from values
    before they hit ``set_section`` because it's not a real config field —
    it's a derived UI-facing summary.
    """
    svc = request.app.state.settings_service
    values = dict(body.values)  # don't mutate the request body

    if section == "llm" and "deployment_mode" in values:
        from agntspace.llm.deployment_mode import (
            VALID_MODES,
            hybrid_tiers_for_mode,
            llm_mode_for_deployment,
            write_routing_config,
        )
        dm = values.pop("deployment_mode")
        if dm not in VALID_MODES:
            raise HTTPException(
                status_code=400,
                detail=f"deployment_mode must be one of {sorted(VALID_MODES)}",
            )
        # Map deployment_mode → underlying [llm].mode
        values["mode"] = llm_mode_for_deployment(dm)
        # Write the routing tier list to the vault-only overlay (never the
        # meta-synced models.yaml) so the user's pick survives a restart.
        skills_dir = getattr(request.app.state.settings, "skills_dir", None)
        if skills_dir:
            ok = write_routing_config(skills_dir, hybrid_tiers_for_mode(dm))
            if not ok:
                log.warning(
                    "deployment_mode=%s: failed to write routing config — "
                    "[llm].mode will be updated but tier routing will not change "
                    "until the YAML is fixed manually",
                    dm,
                )

    result = svc.update_section(section, values)

    # Hot-swap LLM provider when llm settings change. _hot_swap_llm reloads
    # the ModelRouter YAML, which picks up the routing changes we just wrote.
    if section == "llm":
        _hot_swap_llm(request)

    return result


def _hot_swap_llm(request: Request) -> None:
    """Recreate LLM provider and update all cached references after settings change."""
    from agntspace.infra.config import load_settings, reset_settings
    from agntspace.llm.factory import get_provider

    try:
        # Reload settings from disk
        reset_settings()
        settings = load_settings()
        request.app.state.settings = settings

        # Recreate provider with new settings
        credential_store = getattr(request.app.state, "credential_store", None)
        new_active = get_provider(settings, credential_store=credential_store)

        # Free-model: keep the RoutingProvider facade STABLE across a hot-swap.
        # The facade is now installed UNCONDITIONALLY at boot (transparent
        # pass-through when off), so we always keep it here too: swap its inner
        # active provider in place (H8) + invalidate the registry's cached
        # secondaries, so every service's cached `_llm` (the facade) keeps
        # working and the rebind loop below is a no-op. A missing registry (or a
        # non-facade legacy llm) falls back to the raw new provider.
        from agntspace.llm.provider_registry import RoutingProvider
        registry = getattr(request.app.state, "provider_registry", None)
        existing_llm = getattr(request.app.state, "llm", None)
        if registry is not None:
            if isinstance(existing_llm, RoutingProvider):
                existing_llm.set_active(new_active)
                new_llm = existing_llm
            else:
                new_llm = RoutingProvider(new_active, registry)
                machine_service = getattr(request.app.state, "machine_service", None)
                if machine_service is not None:
                    from agntspace.llm.paired_node import PairedNodeProvider

                    new_llm.set_paired_node_provider(PairedNodeProvider(machine_service))
            registry.invalidate()
        else:
            new_llm = new_active
        request.app.state.llm = new_llm

        # Update ModelRouter. In local mode, resolve the active_model against
        # the Ollama tag list so the router never hands out "llama3" when only
        # "llama3:latest" is installed.
        model_router = getattr(request.app.state, "model_router", None)
        if model_router:
            active_provider = settings.llm.local_provider if settings.llm.mode == "local" else settings.llm.cloud_provider
            active_profile = "local" if settings.llm.mode == "local" else settings.llm.quality_profile
            if settings.llm.mode == "local":
                from agntspace.llm.factory import _resolve_ollama_model
                resolved_default = _resolve_ollama_model(settings.llm.local_model)
            else:
                resolved_default = settings.active_model
            model_router._provider = active_provider  # noqa: SLF001
            model_router._profile = active_profile  # noqa: SLF001
            model_router._default_model = resolved_default  # noqa: SLF001
            model_router._mode = settings.llm.mode  # noqa: SLF001
            # Reload the YAML profiles in case reconcile ran
            model_router._load(getattr(settings, "skills_dir", None))  # noqa: SLF001
            # Mode flip → invalidate the local-stack reachability cache so
            # the next resolve() re-probes (Ollama may have just started).
            model_router.invalidate_local_cache()

        # Update all services that cache the provider
        services_with_llm = [
            "agent", "orchestrator", "memory_engine", "kb_service",
            "heartbeat", "daily_cycle", "reflection_service",
            "skillschool", "supervisor",
        ]
        for svc_name in services_with_llm:
            svc = getattr(request.app.state, svc_name, None)
            if svc and hasattr(svc, "_llm"):
                svc._llm = new_llm  # noqa: SLF001

        # Knowledge graph and memory bridge (nested in memory_engine)
        mem = getattr(request.app.state, "memory_engine", None)
        if mem:
            graph = getattr(mem, "_graph", None)
            if graph and hasattr(graph, "_llm"):
                graph._llm = new_llm  # noqa: SLF001

        # Memory-wiki bridge (nested inside daily_cycle)
        dc = getattr(request.app.state, "daily_cycle", None)
        if dc:
            bridge = getattr(dc, "_memory_bridge", None)
            if bridge and hasattr(bridge, "_llm"):
                bridge._llm = new_llm  # noqa: SLF001

        log.info(
            "LLM hot-swap: mode=%s, model=%s",
            settings.llm.mode,
            settings.active_model,
        )
    except Exception as exc:
        log.error("LLM hot-swap failed: %s", exc)


# ---- Health & Reset ----


class ResetRequest(BaseModel):
    categories: list[str] | None = None


class ResetFileRequest(BaseModel):
    path: str


@router.get("/health")
async def vault_health(request: Request) -> dict:
    """Validate system files and return per-file health status."""
    from agntspace.setup.init import validate_vault

    settings = request.app.state.settings
    try:
        result = validate_vault(settings.root_dir)
        return result
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/migrate-frontmatter")
async def migrate_frontmatter(request: Request) -> dict:
    """Backfill date: and agent: fields on existing vault files."""
    from agntspace.vault.migrate_frontmatter import migrate_vault

    settings = request.app.state.settings
    vault = getattr(request.app.state, "vault", None)
    vault_paths = vault.paths if vault else None
    result = migrate_vault(settings.vault_dir, paths=vault_paths)
    return result


@router.post("/reset")
async def factory_reset(request: Request, body: ResetRequest | None = None) -> dict:
    """Reset system files to factory defaults.

    Body: { "categories": ["identity", "memory", "agents", "skills", "security"] }
    Omit categories to reset all. User content is always preserved.
    """
    from agntspace.setup.init import reset_vault

    settings = request.app.state.settings
    categories = body.categories if body else None
    try:
        result = reset_vault(settings.root_dir, categories=categories)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    # Re-initialize agent with fresh files
    agent = getattr(request.app.state, "agent", None)
    if agent:
        await agent.initialize()
        log.info("Agent re-initialized after reset (%s)", result.get("categories"))

    return result


@router.post("/reset-file")
async def reset_single_file(request: Request, body: ResetFileRequest) -> dict:
    """Reset a single system file to its factory default."""
    from agntspace.setup.init import reset_file

    settings = request.app.state.settings
    try:
        result = reset_file(settings.root_dir, body.path)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    # Re-initialize agent
    agent = getattr(request.app.state, "agent", None)
    if agent:
        await agent.initialize()

    return result


# ---- Ollama ----

OLLAMA_BASE = _CANONICAL_OLLAMA_BASE


@router.get("/ollama/models")
async def list_ollama_models() -> dict:
    """List locally available Ollama models.

    If Ollama is not reachable, attempts auto-start before returning offline.
    """
    async def _try_fetch() -> dict | None:
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                resp = await client.get(f"{OLLAMA_BASE}/api/tags")
                resp.raise_for_status()
                data = resp.json()
                models = [m["name"] for m in data.get("models", [])]
                return {"online": True, "models": sorted(models)}
        except Exception:
            return None

    # First attempt
    result = await _try_fetch()
    if result:
        return result

    # Ollama not reachable — try auto-start in a thread (blocking I/O)
    import asyncio

    from agntspace.llm.ollama_discovery import ensure_ollama_running

    started = await asyncio.to_thread(ensure_ollama_running)
    if started:
        result = await _try_fetch()
        if result:
            return {**result, "auto_started": True}

    import shutil

    return {
        "online": False,
        "models": [],
        "installed": shutil.which("ollama") is not None,
    }


@router.post("/ollama/test/{model}")
async def test_ollama_model(model: str) -> StreamingResponse:
    """Interactive health check: stream a short response from the model."""

    prompt = (
        "You are being tested by a user who just installed you. "
        "Say hi, introduce yourself in one SHORT sentence (who you are, what you're good at), "
        "then confirm you're working. Be friendly and a little playful. Keep it under 30 words total."
    )

    async def _stream():
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(60, connect=10)) as client:
                async with client.stream(
                    "POST",
                    f"{OLLAMA_BASE}/api/generate",
                    json={"model": model, "prompt": prompt, "stream": True,
                          "options": {"num_predict": 60}},
                ) as resp:
                    async for line in resp.aiter_lines():
                        if line.strip():
                            yield line + "\n"
        except Exception as exc:
            import json as _json
            yield _json.dumps({"error": str(exc)[:200]}) + "\n"

    return StreamingResponse(_stream(), media_type="application/x-ndjson")


class OllamaPullRequest(BaseModel):
    name: str


@router.post("/ollama/pull")
async def pull_ollama_model(body: OllamaPullRequest) -> StreamingResponse:
    """Pull a model from the Ollama library. Streams progress as JSON lines."""
    from agntspace.api.routes.llm_status import (
        invalidate_local_stack_cache,
        invalidate_probe_cache,
    )

    async def _stream():
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(600, connect=10)) as client:
                async with client.stream(
                    "POST",
                    f"{OLLAMA_BASE}/api/pull",
                    json={"name": body.name, "stream": True},
                ) as resp:
                    async for line in resp.aiter_lines():
                        if line.strip():
                            yield line + "\n"
        finally:
            # Whether the pull succeeded, partially streamed, or errored,
            # the installed-model set may have changed — drop BOTH caches
            # so /api/llm/status + /api/llm/local-stack re-probe Ollama
            # on the next dashboard poll.
            invalidate_local_stack_cache()
            invalidate_probe_cache()

    return StreamingResponse(_stream(), media_type="application/x-ndjson")


@router.delete("/ollama/models/{model}")
async def delete_ollama_model(model: str) -> dict:
    """Delete an Ollama model."""
    from agntspace.api.routes.llm_status import (
        invalidate_local_stack_cache,
        invalidate_probe_cache,
    )

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.request(
                "DELETE",
                f"{OLLAMA_BASE}/api/delete",
                json={"name": model},
            )
            resp.raise_for_status()
            invalidate_local_stack_cache()
            invalidate_probe_cache()
            return {"ok": True}
    except Exception as exc:
        return {"ok": False, "error": str(exc)[:200]}


# ---- Credentials ----


@router.get("/credentials/list")
async def list_credentials(request: Request) -> list[str]:
    """List services with stored credentials."""
    creds = request.app.state.credential_store
    return creds.list_services()


@router.post("/credentials/save")
async def save_credentials(request: Request, body: CredentialRequest) -> dict:
    """Save credentials for a service."""
    creds = request.app.state.credential_store
    creds.set(body.service, body.credentials)
    return {"saved": True, "service": body.service}


@router.delete("/credentials/{service}")
async def delete_credentials(request: Request, service: str) -> dict:
    """Delete credentials for a service."""
    creds = request.app.state.credential_store
    creds.delete(service)
    return {"deleted": True, "service": service}


