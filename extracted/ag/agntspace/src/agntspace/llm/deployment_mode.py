"""Deployment mode — the user-facing 3-value picker for cloud/hybrid/local.

The system has two underlying knobs that control where LLM calls go:

  - ``[llm] mode = "cloud" | "local"`` in config.toml — picks the default
    provider for top-tier work.
  - ``routing.cloud_use_local_for_tiers: list[str]`` in models.yaml — even
    when ``mode=cloud``, sends specific tiers to local Ollama (cost saver).

Combined, three sensible user-facing modes emerge:

  - ``pure_cloud`` — mode=cloud, routing list empty. Every call goes cloud.
  - ``hybrid``     — mode=cloud, routing list is non-empty. Shipped default
                     sends ``fast`` and ``capable`` to the installed free
                     local model while Ollama is running. ``reasoning``
                     (research, REM) stays on the quality profile.
  - ``pure_local`` — mode=local. Every call goes to local Ollama regardless
                     of routing list (routing is moot in local mode).

This module is the ONE place that maps between the two underlying knobs and
the user-facing 3-value picker. The Settings UI calls ``set_deployment_mode``;
the API surfaces ``deployment_mode_from_settings`` so the UI can render the
current pill state.

Power users editing models.yaml directly can still write any tier list they
want (e.g. ``["fast", "capable"]``); the derivation falls through to ``hybrid``
for any non-empty list — we don't try to round-trip arbitrary lists through
the 3-pill picker.
"""

from __future__ import annotations

import logging
import threading
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)


# arch:deterministic — the three user-facing modes are an architectural set,
# not a tunable strategy. Adding a fourth would require UI + API + docs work
# AND a fourth distinct combination of (mode, routing) that produces a
# meaningfully different UX.
PURE_CLOUD = "pure_cloud"
HYBRID = "hybrid"
PURE_LOCAL = "pure_local"
VALID_MODES: frozenset[str] = frozenset({PURE_CLOUD, HYBRID, PURE_LOCAL})

# Default hybrid tier set — what gets routed to local when the user picks
# ``hybrid``. Mirrors the bundled models.yaml default: fast and capable use
# the installed free model; reasoning stays on the quality profile.
HYBRID_DEFAULT_TIERS: tuple[str, ...] = ("fast", "capable")


def deployment_mode_from_settings(
    llm_mode: str,
    cloud_use_local_for_tiers: list[str] | tuple[str, ...] | frozenset[str] | None,
) -> str:
    """Derive the user-facing deployment_mode from the two underlying knobs.

    >>> deployment_mode_from_settings("local", [])
    'pure_local'
    >>> deployment_mode_from_settings("local", ["fast"])
    'pure_local'
    >>> deployment_mode_from_settings("cloud", [])
    'pure_cloud'
    >>> deployment_mode_from_settings("cloud", None)
    'pure_cloud'
    >>> deployment_mode_from_settings("cloud", ["fast"])
    'hybrid'
    >>> deployment_mode_from_settings("cloud", ["fast", "capable"])
    'hybrid'
    """
    if (llm_mode or "").strip().lower() == "local":
        return PURE_LOCAL
    tiers = cloud_use_local_for_tiers or []
    return HYBRID if list(tiers) else PURE_CLOUD


def hybrid_tiers_for_mode(mode: str) -> list[str]:
    """Return the routing tier list to write for a given deployment_mode.

    ``hybrid`` writes the default tier set. ``pure_cloud`` writes empty.
    ``pure_local`` writes empty (routing is moot in local mode but we
    normalize the file so a later switch back to cloud doesn't inherit
    a stale list).

    >>> hybrid_tiers_for_mode("pure_cloud")
    []
    >>> hybrid_tiers_for_mode("hybrid")
    ['fast', 'capable']
    >>> hybrid_tiers_for_mode("pure_local")
    []
    """
    if mode == HYBRID:
        return list(HYBRID_DEFAULT_TIERS)
    return []


def llm_mode_for_deployment(mode: str) -> str:
    """Map deployment_mode → underlying ``[llm] mode`` value.

    >>> llm_mode_for_deployment("pure_cloud")
    'cloud'
    >>> llm_mode_for_deployment("hybrid")
    'cloud'
    >>> llm_mode_for_deployment("pure_local")
    'local'
    """
    return "local" if mode == PURE_LOCAL else "cloud"


# ── The routing overlay — where USER routing choices live ────────────────
#
# ``models.yaml`` is a SHIPPED, meta-synced catalog: SkillSync silently
# re-copies it from defaults on boot whenever hashes diverge, which is
# correct for the catalog channel (profiles, cost-routing rules, the
# ``catalog.refreshed`` stamp reach every vault) and fatally wrong for user
# choices written into it — the user's "Pure cloud" pick reverted to the
# shipped hybrid default on the next restart, for the whole life of the
# deployment-mode picker (user-data-shipped-as-default class, 3rd instance).
#
# User-owned routing state therefore lives in a VAULT-ONLY overlay file that
# is never shipped — ``sync_on_boot()`` iterates only shipped files, so a
# non-shipped sibling is structurally untouchable. ``ModelRouter._load``
# merges the overlay over models.yaml for a CLOSED set of subtrees:
#
#   routing.cloud_use_local_for_tiers   (deployment-mode picker / RoutingPanel)
#   routing.honor_prefer_local          (RoutingPanel)
#   cost_routing.enabled                (RoutingPanel)
#   profiles.local.ollama               (local tier picks / boot reconcile)
#
# Unknown overlay keys are logged and ignored so a future shipped rename
# can't silently resurrect a stale knob.

OVERLAY_FILENAME = "routing-overrides.yaml"

_OVERLAY_HEADER = (
    "# Machine-owned USER routing choices — written by the /llm page, the CLI\n"
    "# and the boot-time tier reconcile. Never shipped, never touched by the\n"
    "# defaults sync, merged over models.yaml by the model router at load.\n"
    "# Delete this file to return every routing choice to the shipped default.\n"
)

_overlay_write_lock = threading.Lock()


def overlay_path(skills_dir: Path) -> Path:
    return skills_dir / "_meta" / "model-routing" / "config" / OVERLAY_FILENAME


def _prune_to_known_keys(data: dict[str, Any]) -> dict[str, Any]:
    """Keep only the overlay's closed key set; log anything unknown."""
    out: dict[str, Any] = {}
    routing_in = data.get("routing")
    if isinstance(routing_in, dict):
        routing: dict[str, Any] = {}
        if "cloud_use_local_for_tiers" in routing_in:
            tiers = routing_in.get("cloud_use_local_for_tiers") or []
            if isinstance(tiers, list):
                routing["cloud_use_local_for_tiers"] = [
                    str(t).strip().lower() for t in tiers if str(t).strip()
                ]
        if "honor_prefer_local" in routing_in:
            routing["honor_prefer_local"] = bool(routing_in["honor_prefer_local"])
        unknown = set(routing_in) - {"cloud_use_local_for_tiers", "honor_prefer_local"}
        if unknown:
            log.warning("routing overlay: ignoring unknown routing keys %s", sorted(unknown))
        if routing:
            out["routing"] = routing
    cost_in = data.get("cost_routing")
    if isinstance(cost_in, dict) and "enabled" in cost_in:
        out["cost_routing"] = {"enabled": bool(cost_in["enabled"])}
    profiles_in = data.get("profiles")
    if isinstance(profiles_in, dict):
        local_ollama = ((profiles_in.get("local") or {}).get("ollama")) if isinstance(profiles_in.get("local"), dict) else None
        if isinstance(local_ollama, dict):
            tiers = {
                k: str(v) for k, v in local_ollama.items()
                if k in ("reasoning", "capable", "fast") and isinstance(v, str) and v.strip()
            }
            if tiers:
                out["profiles"] = {"local": {"ollama": tiers}}
    unknown_top = set(data) - {"routing", "cost_routing", "profiles"}
    if unknown_top:
        log.warning("routing overlay: ignoring unknown top-level keys %s", sorted(unknown_top))
    return out


def read_routing_overrides(skills_dir: Path) -> dict[str, Any]:
    """Read the overlay, pruned to the known key set. {} when absent/broken.

    Never raises — a corrupt overlay degrades to shipped defaults, never to
    a boot failure.
    """
    if not skills_dir:
        return {}
    try:
        import yaml
    except Exception:
        return {}
    path = overlay_path(skills_dir)
    if not path.is_file():
        return {}
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except Exception as e:
        log.error("routing overlay unreadable at %s: %s — using shipped defaults", path, e)
        return {}
    if not isinstance(data, dict):
        return {}
    return _prune_to_known_keys(data)


def write_routing_overrides(skills_dir: Path, patch: dict[str, Any]) -> bool:
    """Merge ``patch`` into the overlay and write it atomically.

    Only the closed key set is accepted (unknown keys are dropped with a
    warning). Within ``routing``/``cost_routing``, a key present in the patch
    replaces the stored value; a subtree value of ``None`` removes that key
    (fall back to the shipped default). ``profiles.local.ollama`` replaces
    per-tier. Serialized behind one lock — the UI PUT and the boot reconcile
    must never interleave a read-merge-write.
    """
    try:
        import yaml
    except Exception:
        log.error("PyYAML not available — cannot write routing overlay")
        return False
    if not skills_dir:
        log.warning("No skills_dir provided — cannot write routing overlay")
        return False

    with _overlay_write_lock:
        current = read_routing_overrides(skills_dir)
        merged: dict[str, Any] = {k: dict(v) for k, v in current.items()}
        for section in ("routing", "cost_routing"):
            if section not in patch:
                continue
            incoming = patch.get(section)
            if incoming is None:
                merged.pop(section, None)
                continue
            if not isinstance(incoming, dict):
                continue
            base = merged.get(section) or {}
            for k, v in incoming.items():
                if v is None:
                    base.pop(k, None)
                else:
                    base[k] = v
            if base:
                merged[section] = base
            else:
                merged.pop(section, None)
        if "profiles" in patch:
            incoming = patch.get("profiles")
            if incoming is None:
                merged.pop("profiles", None)
            elif isinstance(incoming, dict):
                base_t = ((merged.get("profiles") or {}).get("local") or {}).get("ollama") or {}
                inc_t = ((incoming.get("local") or {}).get("ollama")) if isinstance(incoming.get("local"), dict) else None
                if isinstance(inc_t, dict):
                    tiers = dict(base_t)
                    for k, v in inc_t.items():
                        if v is None:
                            tiers.pop(k, None)
                        else:
                            tiers[k] = v
                    if tiers:
                        merged["profiles"] = {"local": {"ollama": tiers}}
                    else:
                        merged.pop("profiles", None)

        cleaned = _prune_to_known_keys(merged)
        path = overlay_path(skills_dir)
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".yaml.tmp")
            tmp.write_text(
                _OVERLAY_HEADER
                + yaml.safe_dump(cleaned, default_flow_style=False, sort_keys=False, allow_unicode=True),
                encoding="utf-8",
            )
            tmp.replace(path)
            log.info("Wrote routing overlay %s: %s", path, cleaned)
            return True
        except Exception as e:
            log.error("Failed to write routing overlay at %s: %s", path, e)
            return False


def seed_routing_overrides_from_legacy(skills_dir: Path, defaults_dir: Path | None) -> bool:
    """One-time boot migration: rescue user routing state written into the
    vault ``models.yaml`` (the pre-overlay write path) into the overlay,
    BEFORE the defaults sync reverts the vault file to shipped.

    Idempotent by construction: runs only while no overlay file exists, and
    only copies subtrees that actually DIVERGE from the shipped models.yaml
    (identical values need no rescue — the shipped default already provides
    them). Returns True when it seeded something.
    """
    if not skills_dir:
        return False
    if overlay_path(skills_dir).exists():
        return False
    try:
        import yaml
    except Exception:
        return False

    vault_path = skills_dir / "_meta" / "model-routing" / "config" / "models.yaml"
    if not vault_path.is_file():
        return False
    shipped_path = None
    if defaults_dir:
        candidate = defaults_dir / "skills" / "_meta" / "model-routing" / "config" / "models.yaml"
        if candidate.is_file():
            shipped_path = candidate

    def _load(p: Path) -> dict:
        try:
            data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    vault = _load(vault_path)
    shipped = _load(shipped_path) if shipped_path else {}

    def _subtree(data: dict, *keys: str):
        node: Any = data
        for k in keys:
            node = node.get(k) if isinstance(node, dict) else None
        return node

    patch: dict[str, Any] = {}
    for keys, patch_builder in (
        (("routing", "cloud_use_local_for_tiers"), lambda v: {"routing": {"cloud_use_local_for_tiers": v}}),
        (("routing", "honor_prefer_local"), lambda v: {"routing": {"honor_prefer_local": v}}),
        (("cost_routing", "enabled"), lambda v: {"cost_routing": {"enabled": v}}),
        (("profiles", "local", "ollama"), lambda v: {"profiles": {"local": {"ollama": v}}}),
    ):
        v_val = _subtree(vault, *keys)
        s_val = _subtree(shipped, *keys)
        if v_val is not None and v_val != s_val:
            sub = patch_builder(v_val)
            for section, body in sub.items():
                if section in patch and isinstance(patch[section], dict) and isinstance(body, dict):
                    patch[section].update(body)
                else:
                    patch[section] = body
    if not patch:
        return False
    ok = write_routing_overrides(skills_dir, patch)
    if ok:
        log.warning(
            "Rescued user routing choices from vault models.yaml into %s "
            "(the vault file is meta-synced and would have reverted them): %s",
            OVERLAY_FILENAME, sorted(patch),
        )
    return ok


def write_routing_config(
    skills_dir: Path,
    tiers: list[str],
    *,
    honor_prefer_local: bool | None = None,
) -> bool:
    """Write the user's routing tier choice (deployment-mode picker / CLI).

    Lands in the OVERLAY, never in the meta-synced ``models.yaml`` — this is
    what makes "Pure cloud" survive a restart. The honor_prefer_local flag is
    only written when explicitly passed, so one Settings change can't
    silently flip it.
    """
    patch: dict[str, Any] = {"routing": {"cloud_use_local_for_tiers": list(tiers)}}
    if honor_prefer_local is not None:
        patch["routing"]["honor_prefer_local"] = bool(honor_prefer_local)
    return write_routing_overrides(skills_dir, patch)


def read_routing_tiers(skills_dir: Path) -> list[str]:
    """Read the EFFECTIVE routing tier list: overlay wins, models.yaml is the
    shipped fallback.

    Returns [] when nothing is configured anywhere. Never raises.
    """
    if not skills_dir:
        return []

    overrides = read_routing_overrides(skills_dir)
    routing_over = overrides.get("routing") or {}
    if "cloud_use_local_for_tiers" in routing_over:
        return list(routing_over["cloud_use_local_for_tiers"])

    try:
        import yaml
    except Exception:
        return []

    models_path = skills_dir / "_meta" / "model-routing" / "config" / "models.yaml"
    if not models_path.is_file():
        return []

    try:
        data = yaml.safe_load(models_path.read_text(encoding="utf-8")) or {}
        routing = data.get("routing", {}) or {}
        tiers = routing.get("cloud_use_local_for_tiers", []) or []
        return [str(t).strip().lower() for t in tiers if t]
    except Exception:
        return []
