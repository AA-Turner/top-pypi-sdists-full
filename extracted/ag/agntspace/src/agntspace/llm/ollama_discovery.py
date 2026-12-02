"""Reconcile local model tiers with what's actually installed in Ollama.

At startup in local mode, we query Ollama's `/api/tags` and check the
`local.ollama.{reasoning,capable,fast}` tiers in `models.yaml`. If any tier
points to a model that isn't installed, we pick a replacement from the
installed set and rewrite the yaml so the ModelRouter loads correct values.

Why: shipped defaults use qwen2.5, but users may only have llama3 or
something else. Daily background tasks (reflection, EOD, memory) go through
tier routing — a stale tier => "Model not found" errors until the user
manually edits the yaml. This makes tier routing self-heal on every boot.

Robust to vault switches: `main.py` runs this before creating ModelRouter,
so every restart (including the one triggered by a vault change) reconciles
against the new vault's `models.yaml`.
"""

from __future__ import annotations

import logging
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import httpx

log = logging.getLogger(__name__)

# 127.0.0.1, NOT localhost (2026-08-16). On Windows `localhost` resolves to
# IPv6 `::1` first; Ollama binds IPv4 only, so every probe waited out a ~2.1 s
# connect timeout on `::1` before falling back — measured 2.31 s vs 0.20 s for
# the SAME /api/tags call. Worse, some callers ran that probe synchronously
# inside async routes, holding the event loop: /api/health went from 3 ms to
# 2.1 s while /api/llm/models was in flight, and every module page fires that
# call in its header. The literal IPv4 loopback is the fix at the source;
# every other module imports THIS name rather than repeating the string.
OLLAMA_BASE = "http://127.0.0.1:11434"

# Track auto-start state so we don't spam attempts
_last_auto_start: float = 0.0
_AUTO_START_COOLDOWN = 120  # seconds between auto-start attempts

# Auto-start wait window — how long to poll for Ollama to come up after we
# spawn `ollama serve`. Bumped 10s → 30s on 2026-05-10 because Windows cold
# starts under boot pressure (heavy graph build, event-loop thrashing) often
# took 11-15s to bind the port. The 10s ceiling produced a misleading
# "spawned but not reachable" warning even when Ollama then came up shortly
# after. Polled at _AUTO_START_POLL_INTERVAL_SECONDS = 0.5s, so 60 attempts.
_AUTO_START_WAIT_SECONDS: float = 30.0  # arch:deterministic — process-startup wait ceiling
_AUTO_START_POLL_INTERVAL_SECONDS: float = 0.5  # arch:deterministic — reachability poll cadence

# Models that shouldn't be used for general agent tasks even if installed
# (embeddings, vision-only, etc.)
_EXCLUDED_PATTERNS = (  # arch:deterministic — model-name substrings that structurally identify embedding/vision models (not chat models); technical fact of how Ollama names these, not a tunable policy
    "embed",
    "nomic-embed",
    "bge",
    "clip",
)


def _installed_models(base_url: str = OLLAMA_BASE, timeout: float = 3.0) -> list[dict[str, Any]]:
    """Query Ollama for installed models.

    Returns a list of dicts with `name` and `params_b` (parameter count in
    billions, float). Empty list if Ollama is offline.
    """
    try:
        resp = httpx.get(f"{base_url}/api/tags", timeout=timeout)
        resp.raise_for_status()
        data = resp.json()
    except Exception as exc:
        log.debug("Ollama discovery: not reachable (%s)", exc)
        return []

    models: list[dict[str, Any]] = []
    for entry in data.get("models", []):
        name = entry.get("name") or entry.get("model")
        if not name:
            continue
        if any(pat in name.lower() for pat in _EXCLUDED_PATTERNS):
            continue
        params_b = _parse_param_size(entry.get("details", {}).get("parameter_size", ""))
        models.append({"name": name, "params_b": params_b})
    return models


def _parse_param_size(s: str) -> float:
    """Parse '70.6B', '8.0B', '500M', '1T' → billions as float. Returns 0.0 on failure.

    "T" suffix (trillion-param models like kimi-k2.6 at 1T) was previously
    unrecognised — the regex matched "1" with empty unit, returning 1.0 (one
    billion), which made the orchestrator's auto-pick treat trillion-param
    models as the SMALLEST option. Fixed 2026-04-30 by extending the unit
    set to {T, B, M} with explicit multipliers.
    """
    if not s:
        return 0.0
    m = re.match(r"([\d.]+)\s*([TBM]?)", s.strip())
    if not m:
        return 0.0
    try:
        val = float(m.group(1))
    except ValueError:
        return 0.0
    unit = m.group(2).upper()
    if unit == "T":
        return val * 1000.0  # trillion → thousands of billions
    if unit == "M":
        return val / 1000.0  # million → fraction of a billion
    return val  # B or unknown → treat as billions


def is_chat_capable(model_name: str) -> bool:
    """True if the model can generate text (i.e. NOT embedding/vision-only).

    Used by the model-tiers validator to reject saving an embedding model
    (e.g. bge-m3) on a chat tier (reasoning/capable/fast). The substring set
    matches `_EXCLUDED_PATTERNS` exactly so auto-pick and validation agree.

    Empty / None → False (defensive — an empty model name shouldn't pass).
    """
    if not model_name:
        return False
    name = model_name.lower()
    bare = name.split("/", 1)[-1] if "/" in name else name
    return not any(pat in bare for pat in _EXCLUDED_PATTERNS)


def _pick_tiers(installed: list[dict[str, Any]]) -> dict[str, str]:
    """Map reasoning/capable/fast to installed model names.

    Strategy:
    - Sort by parameter count descending.
    - reasoning = largest available
    - fast      = smallest available
    - capable   = middle (or largest if only one model)
    """
    if not installed:
        return {}

    ranked = sorted(installed, key=lambda m: m["params_b"], reverse=True)
    names = [m["name"] for m in ranked]

    if len(names) == 1:
        only = names[0]
        return {"reasoning": only, "capable": only, "fast": only}

    if len(names) == 2:
        return {"reasoning": names[0], "capable": names[0], "fast": names[1]}

    return {
        "reasoning": names[0],
        "capable": names[len(names) // 2],
        "fast": names[-1],
    }


def auto_suggest_tiers(installed: list[dict[str, Any]] | None = None) -> dict[str, dict[str, str]]:
    """Public auto-pick API: best installed chat model per tier with rationale.

    Filters out embedding/vision-only models via `_installed_models` (which
    applies `_EXCLUDED_PATTERNS`) before ranking. Callers can pass an explicit
    `installed` list (e.g. tests, or to avoid re-querying Ollama).

    Returns a dict like:
        {
          "reasoning": {"model": "qwen2.5:14b", "reason": "largest chat model installed (14.8B)"},
          "capable":   {"model": "qwen2.5:7b",  "reason": "mid-tier chat model (7.6B)"},
          "fast":      {"model": "qwen2.5:7b",  "reason": "smallest chat model installed (7.6B)"},
        }

    Empty dict when Ollama is offline or no chat-capable models are installed.
    The UI must handle the empty case gracefully (show "no models installed").
    """
    if installed is None:
        installed = _installed_models()
    if not installed:
        return {}

    ranked = sorted(installed, key=lambda m: m.get("params_b", 0.0), reverse=True)

    def _label(model: dict[str, Any], descriptor: str) -> dict[str, str]:
        size = model.get("params_b", 0.0)
        size_part = f" ({size:.1f}B)" if size else ""
        return {"model": model["name"], "reason": f"{descriptor} chat model installed{size_part}"}

    if len(ranked) == 1:
        only = ranked[0]
        return {tier: _label(only, "only") for tier in ("reasoning", "capable", "fast")}

    if len(ranked) == 2:
        biggest, smallest = ranked
        return {
            "reasoning": _label(biggest, "largest"),
            "capable":   _label(biggest, "largest"),
            "fast":      _label(smallest, "smallest"),
        }

    return {
        "reasoning": _label(ranked[0], "largest"),
        "capable":   _label(ranked[len(ranked) // 2], "mid-tier"),
        "fast":      _label(ranked[-1], "smallest"),
    }


def reconcile_local_tiers(skills_dir: Path) -> dict[str, Any]:
    """Reconcile the EFFECTIVE `local.ollama` tiers with installed Ollama models.

    Reads the merged view (routing overlay wins over the shipped models.yaml)
    and writes any repair into the OVERLAY — never into models.yaml, which is
    meta-synced and would revert the repair (and destroy the file's comments)
    on the next boot.

    Returns a result dict:
        {
            "status": "ok" | "skipped" | "unchanged" | "updated",
            "reason": str,
            "installed": list[str],
            "before": dict | None,
            "after": dict | None,
        }
    """
    from agntspace.llm.deployment_mode import read_routing_overrides, write_routing_overrides

    yaml_path = skills_dir / "_meta" / "model-routing" / "config" / "models.yaml"
    if not yaml_path.is_file():
        return {"status": "skipped", "reason": "models.yaml not found", "installed": []}

    installed = _installed_models()
    if not installed:
        return {
            "status": "skipped",
            "reason": "Ollama not reachable or no models installed",
            "installed": [],
        }

    installed_names = {m["name"] for m in installed}

    try:
        import yaml
    except ImportError:
        return {"status": "skipped", "reason": "PyYAML not available", "installed": list(installed_names)}

    try:
        doc = yaml.safe_load(yaml_path.read_text(encoding="utf-8")) or {}
    except Exception as exc:
        log.warning("Failed to parse models.yaml: %s", exc)
        return {"status": "skipped", "reason": f"parse error: {exc}", "installed": list(installed_names)}

    shipped_tiers = (
        ((doc.get("profiles") or {}).get("local") or {}).get("ollama") or {}
    )
    overlay_tiers = (
        ((read_routing_overrides(skills_dir).get("profiles") or {}).get("local") or {}).get("ollama") or {}
    )
    # Effective view: overlay wins per tier — the same merge the router does.
    ollama_tiers = {**shipped_tiers, **overlay_tiers}
    before = dict(ollama_tiers)

    # Check which configured tiers are broken.
    # Strip ollama/ prefix if present — the yaml should store bare names but
    # the UI or hot-swap might have written prefixed values.
    def _bare(n: str) -> str:
        return n.split("/", 1)[-1] if "/" in n else n

    broken = {tier: name for tier, name in ollama_tiers.items() if _bare(name) not in installed_names}

    # Also fill in missing tiers
    missing = [t for t in ("reasoning", "capable", "fast") if t not in ollama_tiers]

    if not broken and not missing:
        return {
            "status": "unchanged",
            "reason": "all local tiers match installed models",
            "installed": sorted(installed_names),
            "before": before,
            "after": before,
        }

    picks = _pick_tiers(installed)
    if not picks:
        return {"status": "skipped", "reason": "no usable models to pick from", "installed": list(installed_names)}

    # Apply fixes: replace broken, fill missing, leave valid tiers alone
    for tier in ("reasoning", "capable", "fast"):
        current = ollama_tiers.get(tier)
        if current and _bare(current) in installed_names:
            continue
        ollama_tiers[tier] = picks[tier]

    ok = write_routing_overrides(
        skills_dir,
        {"profiles": {"local": {"ollama": dict(ollama_tiers)}}},
    )
    if not ok:
        return {"status": "skipped", "reason": "overlay write error", "installed": list(installed_names)}

    log.info(
        "Local model tiers reconciled against Ollama: %s -> %s",
        {k: v for k, v in before.items() if v not in installed_names} or "(missing tiers)",
        {k: ollama_tiers[k] for k in ("reasoning", "capable", "fast") if k in ollama_tiers},
    )
    return {
        "status": "updated",
        "reason": f"broken={list(broken)} missing={missing}",
        "installed": sorted(installed_names),
        "before": before,
        "after": dict(ollama_tiers),
    }


def is_ollama_reachable(base_url: str = OLLAMA_BASE, timeout: float = 2.0) -> bool:
    """Quick check whether Ollama is listening."""
    try:
        resp = httpx.get(f"{base_url}/api/tags", timeout=timeout)
        return resp.status_code == 200
    except Exception:
        return False


def ensure_ollama_running(base_url: str = OLLAMA_BASE) -> bool:
    """Start Ollama if it's installed but not running.

    Returns True if Ollama is now reachable (was already running or
    successfully started).  Returns False if Ollama isn't installed
    or failed to start within the wait window.

    Cooldown: won't attempt more than once per _AUTO_START_COOLDOWN
    seconds to avoid spamming process spawns.
    """
    global _last_auto_start  # noqa: PLW0603

    # Already running — nothing to do
    if is_ollama_reachable(base_url):
        return True

    # Cooldown guard
    now = time.monotonic()
    if now - _last_auto_start < _AUTO_START_COOLDOWN:
        log.debug("Ollama auto-start: skipping — cooldown (%ds remaining)",
                  int(_AUTO_START_COOLDOWN - (now - _last_auto_start)))
        return False

    _last_auto_start = now

    # Find the ollama binary
    ollama_bin = shutil.which("ollama")
    if not ollama_bin:
        log.debug("Ollama auto-start: 'ollama' not found on PATH")
        return False

    # Spawn `ollama serve` as a detached background process
    log.info("Ollama auto-start: launching 'ollama serve' in background")
    try:
        if sys.platform == "win32":
            # Windows: CREATE_NO_WINDOW so no console pops up
            CREATE_NO_WINDOW = 0x08000000  # noqa: N806
            subprocess.Popen(
                [ollama_bin, "serve"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                stdin=subprocess.DEVNULL,
                creationflags=CREATE_NO_WINDOW,
            )
        else:
            # macOS / Linux: detach from session
            subprocess.Popen(
                [ollama_bin, "serve"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                stdin=subprocess.DEVNULL,
                start_new_session=True,
            )
    except Exception as exc:
        log.warning("Ollama auto-start: failed to spawn process — %s", exc)
        return False

    # Wait for it to become reachable. _AUTO_START_WAIT_SECONDS is the
    # ceiling; we poll every _AUTO_START_POLL_INTERVAL_SECONDS.
    attempts = max(1, int(_AUTO_START_WAIT_SECONDS / _AUTO_START_POLL_INTERVAL_SECONDS))
    for attempt in range(attempts):
        time.sleep(_AUTO_START_POLL_INTERVAL_SECONDS)
        if is_ollama_reachable(base_url):
            elapsed = (attempt + 1) * _AUTO_START_POLL_INTERVAL_SECONDS
            log.info("Ollama auto-start: ready after %.1fs", elapsed)
            return True

    log.warning(
        "Ollama auto-start: spawned but not reachable after %.0fs",
        _AUTO_START_WAIT_SECONDS,
    )
    return False


def _ollama_tag(name: str) -> str:
    """``ollama/gemma3:12b`` and ``gemma3:12b`` → ``gemma3:12b``."""
    text = (name or "").strip().lower()
    if text.startswith("ollama/"):
        text = text.split("/", 1)[1]
    return text


def release_other_ollama_models(
    keep: str, *, base_url: str = OLLAMA_BASE, timeout: float = 30.0,
) -> list[str]:
    """Unload resident Ollama models other than ``keep``.

    A receipt photo has to load a vision model on the same GPU as the chat
    model. With the chat model kept resident, a 16GB card has no room and
    the vision call fails before it reads the photo. Ask Ollama to drop the
    others first. Never raises. Returns the names it asked Ollama to unload.
    """
    keep_tag = _ollama_tag(keep)
    if not keep_tag:
        return []
    try:
        resp = httpx.get(f"{base_url}/api/ps", timeout=3.0)
        resp.raise_for_status()
        loaded = resp.json().get("models") or []
    except Exception:
        log.debug("Ollama ps failed while making room for %s", keep, exc_info=True)
        return []
    released: list[str] = []
    for row in loaded:
        if not isinstance(row, dict):
            continue
        name = str(row.get("name") or row.get("model") or "").strip()
        if not name or _ollama_tag(name) == keep_tag:
            continue
        try:
            httpx.post(
                f"{base_url}/api/generate",
                json={"model": name, "keep_alive": 0},
                timeout=timeout,
            )
            released.append(name)
        except Exception:
            log.debug("could not unload Ollama model %s", name, exc_info=True)
    if released:
        log.info("Unloaded Ollama models %s to load %s", released, keep_tag)
    return released
