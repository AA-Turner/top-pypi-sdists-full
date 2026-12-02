"""Model router — resolves agent model tiers to specific LLM models.

Architecture:
- Agents specify `model_tier` in their definition (reasoning, capable, fast)
- Users pick a `quality_profile` in Settings (quality, balanced, economy)
- This module resolves: profile + provider + tier → specific model name

Configuration loaded from skills/_meta/model-routing/config/models.yaml.
Falls back to hardcoded defaults if YAML not found.
"""

from __future__ import annotations

import contextvars
import logging
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from agntspace.llm.free_catalog import (
    bare_ollama_tag,
    merge_local_rows,
    parse_free_models,
    pick_free_chat_model,
    suggest_pull,
)
from agntspace.llm.ollama_discovery import OLLAMA_BASE

log = logging.getLogger(__name__)


# ── P4.3 telemetry — routing decision contextvar ─────────────────────────
#
# Every ModelRouter.resolve() writes its decision into a contextvar so
# downstream observability (CostTracker.record) can persist it without
# every caller having to thread the decision through their call chain.
#
# Per-Task semantics: contextvars are isolated per asyncio.Task by
# design, so parallel resolves in different tasks don't clobber each
# other. Within one task, resolve() → complete() → record() runs
# sequentially and the contextvar holds the right decision when
# record() reads it. A later resolve() in the SAME task overwrites
# the prior decision — but the prior record() has already run by
# then (sequence: resolve → complete → record → resolve → complete →
# record). Stale-read edge case (resolve without subsequent record,
# then a different resolve+record): only matters when an exception
# fires between resolve and record, in which case we never wanted to
# record telemetry for the failed call anyway.


@dataclass(frozen=True)
class RoutingDecision:
    """Telemetry record of one model-tier resolution.

    Written into ``_routing_decision_var`` after every ``resolve()`` call
    so downstream consumers (CostTracker) can persist it without caller
    plumbing changes. Frozen so consumers can't accidentally mutate.
    """

    tier_requested: str
    """Tier the caller asked for (e.g. ``"capable"``). Empty when None passed."""
    tier_resolved: str
    """Tier actually used after cost_routing rules (== tier_requested when no rule fired)."""
    rule_name: str
    """Name of the matched cost_routing rule, or empty string when no rule fired."""
    model_name: str
    """Final model identifier returned by resolve() (e.g. ``"anthropic/claude-haiku-..."``)."""
    assignment_layer: str = ""
    """Free-choice layer that supplied the model: ``"explicit"`` | ``"skill"`` | ``"agent"`` |
    ``"slot"``, or ``""`` for the tier/profile default. Empty on every pre-free-model call so the
    telemetry shape stays backward-compatible."""
    slot: str = ""
    """Named task-slot in play (e.g. ``"ingest"`` / ``"vision"``), or ``""`` when none."""


_routing_decision_var: contextvars.ContextVar[RoutingDecision | None] = contextvars.ContextVar(
    "agntspace_routing_decision", default=None,
)


def current_routing_decision() -> RoutingDecision | None:
    """Return the most recent ``RoutingDecision`` set in the current
    asyncio Task's context, or None if no ``resolve()`` has run yet
    in this Task. Used by ``CostTracker.record()`` to persist tier
    telemetry alongside cost data.
    """
    return _routing_decision_var.get()


@contextmanager
def routing_decision_scope(decision: RoutingDecision | None = None):
    """Isolate auxiliary model calls from the enclosing run's cost telemetry."""
    token = _routing_decision_var.set(decision)
    try:
        yield
    finally:
        _routing_decision_var.reset(token)


def _set_routing_decision(decision: RoutingDecision) -> None:
    """Internal — set the contextvar. Used only by ``ModelRouter.resolve()``."""
    _routing_decision_var.set(decision)

# Hardcoded fallback — used when YAML config not found. Mirrors the
# shipped models.yaml (routing refreshed 2026-10-03 on the owner's approval:
# Fable 5.1 / Opus 5.5 / Sonnet 5.5, GPT-6.1 Sol + GPT-6 Luna in the
# balanced OpenAI row, Gemini 3.8 Flash, Grok 4.7). Anthropic IDs are
# official ALIASES — never append date suffixes.
_FALLBACK_PROFILES: dict[str, dict[str, dict[str, str]]] = {
    "quality": {
        "anthropic": {
            "reasoning": "claude-fable-5-1",
            "capable": "claude-opus-5-5",
            "fast": "claude-haiku-4-5",
        },
        "openai": {
            "reasoning": "gpt-6-astra",
            "capable": "gpt-5.6-terra",
            "fast": "gpt-5.6-luna",
        },
        "gemini": {
            "reasoning": "gemini-3.1-pro-preview",
            "capable": "gemini-3.8-flash",
            "fast": "gemini-3.1-flash-lite",
        },
        "xai": {
            "reasoning": "grok-4.7",
            "capable": "grok-4.7",
            "fast": "grok-4.3",
        },
    },
    "balanced": {
        "anthropic": {
            "reasoning": "claude-opus-5-5",
            "capable": "claude-sonnet-5-5",
            "fast": "claude-haiku-4-5",
        },
        "openai": {
            "reasoning": "gpt-6.1-sol",
            "capable": "gpt-5.6-luna",
            "fast": "gpt-6-luna",
        },
        "gemini": {
            "reasoning": "gemini-3.8-flash",
            "capable": "gemini-3.8-flash",
            "fast": "gemini-3.1-flash-lite",
        },
        "xai": {
            "reasoning": "grok-4.7",
            "capable": "grok-4.3",
            "fast": "grok-4.3",
        },
    },
    "economy": {
        "anthropic": {
            "reasoning": "claude-sonnet-5-5",
            "capable": "claude-haiku-4-5",
            "fast": "claude-haiku-4-5",
        },
        "openai": {
            "reasoning": "gpt-5.6-luna",
            "capable": "gpt-5.4-mini",
            "fast": "gpt-5.4-nano",
        },
        "gemini": {
            "reasoning": "gemini-3.8-flash",
            "capable": "gemini-3.1-flash-lite",
            "fast": "gemini-3.1-flash-lite",
        },
        "xai": {
            "reasoning": "grok-4.3",
            "capable": "grok-4.3",
            "fast": "grok-4.3",
        },
    },
}

_DEFAULT_TIER = "capable"

_VALID_TIERS: frozenset[str] = frozenset({"reasoning", "capable", "fast"})  # arch:deterministic — closed enum locked by pricing-model hierarchy (reasoning > capable > fast); unknown tiers in YAML fall back to caller's tier rather than crash, see _apply_cost_routing
_RULE_OPS: frozenset[str] = frozenset({"lt", "lte", "gt", "gte", "eq", "ne", "in"})  # arch:deterministic — closed set of comparison operators in cost_routing rule grammar; suffix-on-field-name pattern, adding an op requires one entry here + one branch in _eval_predicate

# arch:deterministic — fallback capability matrix when capabilities.yaml is
# missing or malformed. Conservative defaults: cloud tiers get reliable
# everything, local models get patched tool calling with unreliable JSON
# and no vision. The real vocabulary lives in the YAML; this is the
# safety net so first boot / corrupted YAML never crashes capability
# queries. Identical shape to capabilities.yaml.
_FALLBACK_CAPABILITIES: dict[str, Any] = {
    "profiles": {
        p: {
            t: {
                "tool_calling": "reliable",
                "json_mode": "reliable",
                "vision": "reliable" if p == "quality" else ("reliable" if t != "fast" else "unavailable"),
                "streaming": "reliable",
                "ctx_window": 200000 if p == "quality" else 128000,
            }
            for t in ("reasoning", "capable", "fast")
        }
        for p in ("quality", "balanced", "economy")
    },
    "local_models": {
        "_default": {
            "tool_calling": "patched",
            "json_mode": "unreliable",
            "vision": "unavailable",
            "streaming": "reliable",
            "ctx_window": 8000,
        }
    },
    # Free-model: capability lookup for arbitrary CLOUD models keyed by name
    # (longest-prefix). The real catalog lives in capabilities.yaml `models:`;
    # this is the safety net. `_default` is conservative `unknown` so an
    # undeclared cloud model is gated OFF until declared or litellm-resolved
    # (callers must degrade) rather than wrongly assumed capable.
    "models": {
        "_default": {
            "tool_calling": "unknown",
            "json_mode": "unknown",
            "vision": "unknown",
            "streaming": "reliable",
            "ctx_window": 0,
        }
    },
}

# Capability levels that mean "the feature works and you can rely on it
# either directly or via the skill-driven patches." Everything else
# (unreliable, unavailable, unknown) means callers MUST have a fallback
# or degrade explicitly. Kept as a module-level frozenset so downstream
# callers can import it without re-typing the literal.
CAPABILITY_OK_LEVELS = frozenset({"reliable", "patched"})


def _deep_merge_capabilities(base: dict, override: dict) -> dict:
    """Recursively merge `override` on top of `base`.

    Leaves in `override` replace leaves in `base`; nested dicts merge
    per-key. Lists and scalars in `override` fully replace their
    counterparts in `base` — deep-merging into lists is rarely what a
    YAML author means and causes surprising behavior. Returns a new
    dict; neither input is mutated.

    Used specifically by the capability-matrix loader so a user YAML
    that declares only some fields for a tier still inherits the
    remaining fields from `_FALLBACK_CAPABILITIES`. Without this, a
    single-field YAML override wiped all other fields for that tier.
    """
    if not isinstance(override, dict):
        return override if override is not None else base
    result: dict = {}
    # Start from base keys
    for key, base_val in base.items():
        if key in override:
            ov_val = override[key]
            if isinstance(base_val, dict) and isinstance(ov_val, dict):
                result[key] = _deep_merge_capabilities(base_val, ov_val)
            else:
                result[key] = ov_val
        else:
            result[key] = base_val
    # Add keys that are in override but not in base
    for key, ov_val in override.items():
        if key not in result:
            result[key] = ov_val
    return result


class ModelRouter:
    """Resolves model tiers to specific model names."""

    # arch:deterministic — cache TTL for the local-stack reachability probe.
    # 30 s balances "freshly accurate when Ollama just came up" against
    # "don't probe localhost on every single resolve()". Calls within the
    # window reuse the prior verdict.
    _LOCAL_REACHABLE_TTL_SECONDS = 30.0

    def __init__(
        self,
        provider: str = "anthropic",
        profile: str = "balanced",
        default_model: str = "",
        skills_dir: Path | None = None,
        *,
        mode: str = "cloud",
    ) -> None:
        self._provider = provider
        self._profile = profile
        self._default_model = default_model
        self._mode = mode
        self._profiles: dict[str, Any] = {}
        self._capabilities: dict[str, Any] = {}
        # Hybrid-routing state — populated by _load() from models.yaml's
        # `routing:` block, defaults preserve pre-routing behavior.
        self._cloud_use_local_for_tiers: frozenset[str] = frozenset()
        self._honor_prefer_local: bool = False
        # P4.3 — cost-aware routing state. Populated from the
        # ``cost_routing:`` YAML block. ``_cost_routing_enabled`` is the
        # master kill switch; ``_cost_routing_rules`` is the ordered
        # rule list evaluated first-match-wins. Empty list = byte-identical
        # legacy behavior (only callers that explicitly pass ``signals``
        # could see a change, and an empty rule list means signals are
        # ignored).
        self._cost_routing_enabled: bool = False
        self._cost_routing_rules: list[dict[str, Any]] = []
        # Reachability cache — _local_reachable_at is the monotonic time of
        # last probe, _local_reachable is the result. Both reset on
        # `invalidate_local_cache()`.
        self._local_reachable: bool | None = None
        self._local_reachable_at: float = 0.0
        # Installed Ollama tags, same TTL as the reachability probe. None
        # means "not probed yet". Chat Auto reads this; it never selects a
        # paid model on its own.
        self._installed_tags: set[str] | None = None
        self._installed_tags_at: float = 0.0
        self._free_models: list[dict[str, Any]] = []
        # Free-model-per-task — optional assignment layers read from
        # assignments.yaml. Disabled by default: when _assignments_enabled is
        # False, resolve_for() is a pure pass-through to resolve() (byte-
        # identical legacy behavior). Reset + repopulated by _load() on every
        # (re)load, including hot-swap, so stale assignments never linger.
        self._assignments_enabled: bool = False
        self._assignments: dict[str, dict[str, Any]] = {
            "slots": {}, "agents": {}, "skills": {}, "fallbacks": {},
        }
        # Per-slot capability requirements (the H5 save-gate strategy). Maps
        # slot name → list of capability names the assigned model must support
        # (e.g. {"chat": ["tool_calling"], "vision": ["vision"]}). Read from
        # assignments.yaml's `slot_requirements:` block; empty = no slot is
        # gated. Reset + repopulated by _load() so a hot-swap can't keep a
        # stale requirement set.
        self._slot_requirements: dict[str, list[str]] = {}
        # Tool-critical slots (H5 two-tier gate): a slot here that can't meet
        # its requirement (and has no capable fallback) is REJECTED at save;
        # other slots only warn. From assignments.yaml `tool_critical_slots:`.
        self._tool_critical_slots: frozenset[str] = frozenset()
        # Per-model capability cache for the litellm.get_model_info fallback
        # (free-model: cloud models not declared in capabilities.yaml). Maps
        # model name → caps dict or None (negative cache so we don't re-probe
        # litellm for the same unknown model on every capability query).
        self._litellm_caps_cache: dict[str, Any] = {}
        # Cross-process hot-reload (so `model-routing on` / an assignment edit on
        # ANY process reaches the worker + scheduler within seconds, not just the
        # web process that handled the PUT). _skills_dir + the per-file mtimes are
        # captured at each _load; maybe_hot_reload() re-reads when they change,
        # throttled by _RELOAD_CHECK_TTL. Same pattern as the identity-file /
        # CONTRACT mtime reload.
        self._skills_dir: Path | None = skills_dir
        self._config_mtimes: dict[str, float] = {}
        self._last_reload_check: float = 0.0
        self._load(skills_dir)

    # arch:deterministic — throttle for the config-file mtime poll. 5 s balances
    # "an assignment change applies promptly across processes" against "don't
    # stat 4 files on every resolve()".
    _RELOAD_CHECK_TTL = 5.0
    _CONFIG_FILES = ("models.yaml", "capabilities.yaml", "capabilities-overrides.yaml", "assignments.yaml", "routing-overrides.yaml")  # noqa: RUF012  # arch:deterministic — fixed config-file names polled for mtime hot-reload, not strategy

    def _config_path(self, fname: str) -> Path | None:
        if not self._skills_dir:
            return None
        return Path(self._skills_dir) / "_meta" / "model-routing" / "config" / fname

    def _snapshot_config_mtimes(self) -> dict[str, float]:
        out: dict[str, float] = {}
        for fname in self._CONFIG_FILES:
            p = self._config_path(fname)
            try:
                out[fname] = p.stat().st_mtime if p and p.is_file() else 0.0
            except Exception:
                out[fname] = 0.0
        return out

    def maybe_hot_reload(self) -> None:
        """Reload the routing YAMLs if any changed on disk (throttled).

        Lets an assignment change made by one process (the web PUT) propagate to
        every other process (worker, scheduler) within ~5 s without a restart —
        each process's router re-reads the file on its next resolve. Note: the
        RoutingProvider facade (cross-PROVIDER routing) is still per-process and
        installed at boot, so a flipped-on flag enables SAME-provider assignments
        everywhere immediately; cross-provider routing on a process that booted
        with the flag off still needs that process to restart. Never raises.
        """
        import time

        if not self._skills_dir:
            return
        now = time.monotonic()
        if (now - self._last_reload_check) < self._RELOAD_CHECK_TTL:
            return
        self._last_reload_check = now
        try:
            if self._snapshot_config_mtimes() != self._config_mtimes:
                log.debug("ModelRouter: config changed on disk — hot-reloading")
                self._load(self._skills_dir)
        except Exception:
            log.debug("ModelRouter.maybe_hot_reload failed", exc_info=True)

    def _load(self, skills_dir: Path | None) -> None:
        """Load model routing config from YAML, fall back to hardcoded."""
        self._skills_dir = skills_dir
        self._profiles = _FALLBACK_PROFILES
        self._capabilities = _FALLBACK_CAPABILITIES
        # Reset assignment state on every (re)load so a hot-swap that drops
        # the YAML, or a corrupted file, falls back to legacy tier behavior
        # rather than keeping a stale map.
        self._assignments_enabled = False
        self._assignments = {"slots": {}, "agents": {}, "skills": {}, "fallbacks": {}}
        self._slot_requirements = {}
        self._tool_critical_slots = frozenset()
        self._tool_round_output: dict[str, Any] = {}
        self._free_models = []

        if not skills_dir:
            return

        try:
            import yaml
        except Exception:
            return

        models_path = skills_dir / "_meta" / "model-routing" / "config" / "models.yaml"
        if models_path.is_file():
            try:
                data = yaml.safe_load(models_path.read_text(encoding="utf-8")) or {}
                self._profiles = data.get("profiles", {}) or _FALLBACK_PROFILES
                ollama_block = data.get("ollama") or {}
                self._free_models = parse_free_models(
                    ollama_block.get("free_models") if isinstance(ollama_block, dict) else None
                )
                routing = data.get("routing", {}) or {}
                tiers = routing.get("cloud_use_local_for_tiers", []) or []
                if isinstance(tiers, list):
                    # Coerce to strings + lower() so a YAML author who writes
                    # `[Fast, FAST]` doesn't silently mismatch our internal
                    # tier-name vocabulary (which is lowercase).
                    self._cloud_use_local_for_tiers = frozenset(
                        str(t).strip().lower() for t in tiers if t
                    )
                self._honor_prefer_local = bool(routing.get("honor_prefer_local", False))
                # Output ceilings for tool-bearing rounds (2026-09-18).
                _out = data.get("tool_round_output", {}) or {}
                self._tool_round_output = _out if isinstance(_out, dict) else {}
                # P4.3 — cost-aware routing block. Optional; absent block
                # means cost-routing is off and resolve() behaves exactly
                # as before for every caller (with or without signals).
                cost_block = data.get("cost_routing", {}) or {}
                if isinstance(cost_block, dict):
                    self._cost_routing_enabled = bool(cost_block.get("enabled", False))
                    raw_rules = cost_block.get("rules", []) or []
                    if isinstance(raw_rules, list):
                        # Each rule is normalised at load time so the
                        # hot path (rule evaluation per resolve call)
                        # does no per-rule shape checking. Drops broken
                        # rules silently — a misformed rule never breaks
                        # the router; it just doesn't fire.
                        self._cost_routing_rules = [
                            r for r in raw_rules
                            if isinstance(r, dict) and isinstance(r.get("when"), dict)
                            and str(r.get("override_tier", "")).lower() in _VALID_TIERS
                        ]
                log.debug(
                    "Model routing loaded from YAML: %d profiles, hybrid_tiers=%s, honor_prefer_local=%s, cost_routing=%s (%d rules)",
                    len(self._profiles),
                    sorted(self._cloud_use_local_for_tiers),
                    self._honor_prefer_local,
                    self._cost_routing_enabled,
                    len(self._cost_routing_rules),
                )
            except Exception:
                log.warning("Failed to load model routing YAML, using fallback")

        # USER routing choices — the vault-only overlay wins over the shipped
        # models.yaml for its closed key set (routing knobs, cost_routing
        # enable, local tier picks). models.yaml is meta-synced (reverted to
        # shipped on boot), so anything the user changes MUST live here or it
        # doesn't survive a restart. Read through deployment_mode so there is
        # exactly one definition of the overlay's schema.
        try:
            from agntspace.llm.deployment_mode import read_routing_overrides

            overrides = read_routing_overrides(Path(skills_dir))
            routing_over = overrides.get("routing") or {}
            if "cloud_use_local_for_tiers" in routing_over:
                self._cloud_use_local_for_tiers = frozenset(
                    routing_over["cloud_use_local_for_tiers"]
                )
            if "honor_prefer_local" in routing_over:
                self._honor_prefer_local = bool(routing_over["honor_prefer_local"])
            cost_over = overrides.get("cost_routing") or {}
            if "enabled" in cost_over:
                self._cost_routing_enabled = bool(cost_over["enabled"])
            local_over = ((overrides.get("profiles") or {}).get("local") or {}).get("ollama") or {}
            if local_over:
                if self._profiles is _FALLBACK_PROFILES:
                    # Never mutate the module-level fallback dict.
                    self._profiles = {k: dict(v) for k, v in _FALLBACK_PROFILES.items()}
                local_block = self._profiles.setdefault("local", {})
                merged_tiers = dict(local_block.get("ollama") or {})
                merged_tiers.update(local_over)
                local_block["ollama"] = merged_tiers
            if overrides:
                log.debug("Routing overlay applied: %s", sorted(overrides))
        except Exception:
            log.warning("Failed to apply routing overlay, using shipped values", exc_info=True)

        caps_path = skills_dir / "_meta" / "model-routing" / "config" / "capabilities.yaml"
        if caps_path.is_file():
            try:
                data = yaml.safe_load(caps_path.read_text(encoding="utf-8")) or {}
                # Deep-merge so a partial YAML (e.g. a user who only sets
                # `profiles.balanced.fast.vision: reliable`) still inherits
                # the other fields for that tier from `_FALLBACK_CAPABILITIES`.
                # Shallow-merge was a bug — it silently wiped ctx_window,
                # streaming, tool_calling, json_mode when a user declared
                # any single cap for a tier.
                merged = _deep_merge_capabilities(_FALLBACK_CAPABILITIES, data)
                self._capabilities = merged
                log.debug(
                    "Capability matrix loaded: %d profiles, %d local model families",
                    len(merged.get("profiles", {}) or {}),
                    len(merged.get("local_models", {}) or {}),
                )
            except Exception:
                log.warning("Failed to load capabilities YAML, using fallback")

        # Free-model H4 — user capability overrides. A SEPARATE small file so
        # user-asserted capabilities for brand-new / custom / mis-detected
        # models never touch (and never lose the comments of) the shipped
        # capabilities.yaml. Deep-merged ON TOP of the matrix loaded above, so
        # an override of e.g. `models["acme/x"].tool_calling: reliable` wins.
        overrides_path = (
            skills_dir / "_meta" / "model-routing" / "config" / "capabilities-overrides.yaml"
        )
        if overrides_path.is_file():
            try:
                ov = yaml.safe_load(overrides_path.read_text(encoding="utf-8")) or {}
                if isinstance(ov, dict) and ov:
                    self._capabilities = _deep_merge_capabilities(self._capabilities, ov)
                    # An override for a specific model invalidates any cached
                    # litellm negative result so the new caps take effect now.
                    for m in (ov.get("models") or {}):
                        self._litellm_caps_cache.pop(str(m), None)
            except Exception:
                log.warning("Failed to load capability overrides YAML")

        # Free-model-per-task assignment map. Optional + flag-gated. Absent
        # block / malformed YAML / disabled flag all mean "legacy tier
        # behavior" — resolve_for() pass-through. Same fail-soft posture as
        # the cost_routing + capabilities loads above.
        assignments_path = (
            skills_dir / "_meta" / "model-routing" / "config" / "assignments.yaml"
        )
        if assignments_path.is_file():
            try:
                data = yaml.safe_load(assignments_path.read_text(encoding="utf-8")) or {}
                self._assignments_enabled = bool(data.get("enabled", False))
                for block_key in ("slots", "agents", "skills", "fallbacks", "workflows"):
                    block = data.get(block_key, {})
                    if isinstance(block, dict):
                        # Stringify keys so YAML ints / odd keys can't break
                        # lookups; values pass through verbatim (tier name |
                        # provider/model | auto | fallback list).
                        self._assignments[block_key] = {str(k): v for k, v in block.items()}
                # Slot capability requirements (H5 gate). Coerce each value to a
                # clean list of capability-name strings; drop malformed entries
                # so one bad line never breaks the gate.
                reqs = data.get("slot_requirements", {})
                if isinstance(reqs, dict):
                    parsed: dict[str, list[str]] = {}
                    for slot_name, caps in reqs.items():
                        if isinstance(caps, str):
                            caps = [caps]
                        if isinstance(caps, (list, tuple)):
                            cap_list = [str(c).strip() for c in caps if str(c).strip()]
                            if cap_list:
                                parsed[str(slot_name)] = cap_list
                    self._slot_requirements = parsed
                crit = data.get("tool_critical_slots", [])
                if isinstance(crit, (list, tuple)):
                    self._tool_critical_slots = frozenset(
                        str(s).strip() for s in crit if str(s).strip()
                    )
                log.debug(
                    "Assignments loaded: enabled=%s slots=%d agents=%d skills=%d fallbacks=%d",
                    self._assignments_enabled,
                    len(self._assignments["slots"]),
                    len(self._assignments["agents"]),
                    len(self._assignments["skills"]),
                    len(self._assignments["fallbacks"]),
                )
            except Exception:
                log.warning("Failed to load assignments YAML, using legacy tier behavior")

        # Capture the config-file mtimes so maybe_hot_reload() can detect a
        # cross-process change without re-parsing on every poll.
        self._config_mtimes = self._snapshot_config_mtimes()

    def resolve(
        self,
        model_tier: str | None = None,
        *,
        prefer_local: bool = False,
        force_cloud: bool = False,
        signals: dict[str, Any] | None = None,
    ) -> str:
        """Resolve a model tier to a specific model name.

        Args:
            model_tier: "reasoning", "capable", or "fast". None → default tier.
            prefer_local: caller hint that THIS specific call should run on
                the local stack if reachable (e.g. gated-content writes,
                privacy-sensitive flows). In cloud mode, honored only when
                routing.honor_prefer_local is True. In local mode, ignored
                (everything is already local).
            force_cloud: caller hint that THIS specific call MUST stay on
                the cloud provider regardless of hybrid-routing rules
                (e.g. interactive chat, where latency + quality matter
                more than cost). Always respected.
            signals: optional dict of input characteristics — input_chars,
                tool_count, has_images, skill, caller. When provided AND
                the ``cost_routing`` YAML block is enabled, rules are
                evaluated first-match-wins to override the requested
                tier. Empty/missing signals = caller's tier is honored
                exactly. P4.3. NEVER raises on malformed signals.

        Returns:
            Specific model name (e.g. "openai/gpt-5.4" or "ollama/qwen2.5:7b").
        """
        orig_tier = (model_tier or _DEFAULT_TIER).lower()
        tier = orig_tier
        rule_name = ""

        # ---- P4.3 cost-aware routing (first-match-wins) ---------------
        # Applied BEFORE hybrid routing so the chosen tier flows into the
        # hybrid_tiers check naturally — a rule that downgrades capable
        # → fast in cloud mode stays on the local stack, and a rule that
        # upgrades a very long input to reasoning leaves the local list.
        if signals:
            tier, rule_name = self._apply_cost_routing(tier, signals)

        # ---- hybrid routing decision (cloud mode only) ----------------
        # In local mode the active provider IS ollama, so resolve() already
        # returns the local model. Hybrid only applies when the active
        # provider is a cloud provider AND this specific call wants local.
        if self._mode == "cloud" and not force_cloud:
            should_route_local = (
                tier in self._cloud_use_local_for_tiers
                or (prefer_local and self._honor_prefer_local)
            )
            if should_route_local and self._local_reachable_cached():
                local_model = self._hybrid_local_model(tier)
                if local_model:
                    final = self._ensure_ollama_prefix(local_model)
                    self._record_telemetry(
                        tier_requested=orig_tier, tier_resolved=tier,
                        rule_name=rule_name, model_name=final,
                    )
                    return final
                # Fall through — local stack reachable but no model assigned
                # to this tier. The cloud answer is still better than 500ing.

        # ---- standard cloud / native-local resolution -----------------
        profile_data = self._profiles.get(self._profile, {})
        provider_data = profile_data.get(self._provider, {})
        model = provider_data.get(tier)

        if model:
            final = self._ensure_prefix(model, provider=self._provider)
        elif self._default_model:
            # Fallback chain: default model → capable tier → provider default
            final = self._ensure_prefix(self._default_model)
        else:
            capable = provider_data.get("capable")
            if capable:
                final = self._ensure_prefix(capable, provider=self._provider)
            else:
                final = self._ensure_prefix(self._default_model or "claude-sonnet-4-20250514")

        self._record_telemetry(
            tier_requested=orig_tier, tier_resolved=tier,
            rule_name=rule_name, model_name=final,
        )
        return final

    def resolve_for(
        self,
        model_tier: str | None = None,
        *,
        slot: str | None = None,
        agent_key: str | None = None,
        skill: str | None = None,
        workflow: str | None = None,
        model: str | None = None,
        prefer_local: bool = False,
        force_cloud: bool = False,
        signals: dict[str, Any] | None = None,
    ) -> str:
        """Resolve a model for a task, honoring optional free-choice layers.

        Precedence (high→low, first concrete value wins):

            1. ``model``     — explicit per-call override. Always wins.
            2. ``skill``     — per-skill assignment from assignments.yaml.
            3. ``agent_key`` — per-agent assignment.
            4. ``slot``      — named task-slot assignment (chat/ingest/vision/…).
            5. tier+profile  — delegates to the UNCHANGED ``resolve()``.

        An assignment value may be a tier name ("capable" → re-enters profile
        mapping + cost-routing + hybrid-local), a concrete "provider/model"
        (returned verbatim, cost-routing bypassed because the user pinned an
        exact model on purpose), or "auto"/"inherit"/empty (skip that layer,
        fall through to the next).

        **Backward-compatible by construction:** when ``assignments.enabled``
        is False (the default) OR no slot/agent/skill/model is supplied AND the
        maps are empty, this is a pure pass-through to ``resolve()`` — byte-
        identical to pre-free-model behavior. ``resolve()`` is never modified.
        """
        self.maybe_hot_reload()  # cross-process: pick up an assignment edit within ~5s
        # 1. Explicit per-call model wins always — even with assignments off.
        #    Mirrors the existing `model.strip() or resolve(...)` precedent at
        #    agent.py:process_task, so wiring resolve_for in there is a no-op.
        if isinstance(model, str) and model.strip():
            return self._finalize_assignment(
                model.strip(), layer="explicit", slot=slot, model_tier=model_tier,
                signals=signals, prefer_local=prefer_local, force_cloud=force_cloud,
            )

        # 2-5. Assignment layers (skill > workflow > agent > slot), only when
        # enabled. `workflow` lets the user pin a model for a whole named
        # workflow (e.g. the wiki pipeline) above the per-agent/slot defaults;
        # a per-skill assignment still wins (most specific intent).
        if self._assignments_enabled:
            for layer, key in (
                ("skill", skill),
                ("workflow", workflow),
                ("agent", agent_key),
                ("slot", slot),
            ):
                value = self._assignment_value(layer, key)
                if value:
                    resolved = self._finalize_assignment(
                        value, layer=layer, slot=slot, model_tier=model_tier,
                        signals=signals, prefer_local=prefer_local, force_cloud=force_cloud,
                    )
                    return self._apply_capability_fallback(resolved, slot)

        # 5. Tier/profile default — the unmodified legacy path.
        resolved = self.resolve(
            model_tier, prefer_local=prefer_local, force_cloud=force_cloud, signals=signals,
        )
        return self._apply_capability_fallback(resolved, slot)

    def _assignment_value(self, layer: str, key: str | None) -> str:
        """Return the assigned value for one layer/key, or "" when there is no
        usable assignment.

        "" is returned for a missing key, a non-string value, or the inherit
        sentinels ("auto"/"inherit"/empty) — each means "skip this layer".
        ``layer`` is the singular form ("slot"/"agent"/"skill"/"workflow");
        the map key is its plural.
        """
        if not key:
            return ""
        block = self._assignments.get(f"{layer}s", {})
        if not isinstance(block, dict):
            return ""
        raw = block.get(str(key))
        if not isinstance(raw, str):
            return ""
        value = raw.strip()
        if not value or value.lower() in ("auto", "inherit"):
            return ""
        return value

    def _finalize_assignment(
        self,
        value: str,
        *,
        layer: str,
        slot: str | None,
        model_tier: str | None,
        signals: dict[str, Any] | None,
        prefer_local: bool,
        force_cloud: bool,
    ) -> str:
        """Turn a resolved assignment ``value`` into a final model name.

        A tier name re-enters ``resolve()`` (so profile mapping, cost-routing
        and hybrid-local routing still apply); a concrete model is returned
        verbatim via ``_ensure_prefix`` (cost-routing bypassed). Either way the
        routing telemetry records which assignment layer + slot supplied it.
        """
        requested = (model_tier or _DEFAULT_TIER).lower()
        if value.lower() in _VALID_TIERS:
            # Tier value: re-enter resolve() for full profile/cost/hybrid logic.
            # resolve() stamps an ACCURATE decision first — its tier_resolved +
            # rule_name already reflect any cost-routing downgrade / hybrid-local
            # override on the assignment tier. We MUST preserve those and only
            # overlay the assignment origin (layer + slot) + restore the
            # caller's original requested tier, or /costs + /decisions would
            # show a tier that doesn't match the model that was actually used.
            final = self.resolve(
                value.lower(), prefer_local=prefer_local,
                force_cloud=force_cloud, signals=signals,
            )
            prior = _routing_decision_var.get()
            if prior is not None:
                self._record_telemetry(
                    tier_requested=requested,             # original caller tier
                    tier_resolved=prior.tier_resolved,    # real final tier (post cost-routing)
                    rule_name=prior.rule_name,            # real cost-routing rule, if any
                    model_name=prior.model_name,          # == final
                    assignment_layer=layer, slot=slot or "",
                )
            else:
                # resolve() didn't stamp (shouldn't happen) — best-effort.
                self._record_telemetry(
                    tier_requested=requested, tier_resolved=value.lower(), rule_name="",
                    model_name=final, assignment_layer=layer, slot=slot or "",
                )
            return final
        # Concrete model — verbatim, cost-routing bypassed.
        final = self._ensure_prefix(value)
        self._record_telemetry(
            tier_requested=requested, tier_resolved="", rule_name="",
            model_name=final, assignment_layer=layer, slot=slot or "",
        )
        return final

    def assigned_model_for(
        self,
        *,
        slot: str | None = None,
        agent_key: str | None = None,
        skill: str | None = None,
        signals: dict[str, Any] | None = None,
    ) -> str | None:
        """Return the concrete model ASSIGNED to this slot/agent/skill, or None.

        Unlike ``resolve_for``, this does NOT fall back to a tier default — None
        means "no active assignment; use the caller's existing default model".
        This fits surfaces that have no ``model_tier`` of their own: interactive
        chat uses the configured provider model, not a tier, so a chat turn
        passes the result straight to ``model=`` — None → the provider's
        configured model (byte-identical to today), a concrete value → the
        assigned model (which the RoutingProvider facade routes, cross-provider
        if needed).

        Precedence skill > agent > slot (same as ``resolve_for``). Returns None
        when the assignments flag is off OR every layer is auto/unset. A
        tier-name assignment resolves through the profile; a concrete model is
        returned verbatim (prefixed). The chosen layer is stamped into routing
        telemetry just like ``resolve_for``.
        """
        self.maybe_hot_reload()  # cross-process: pick up an assignment edit within ~5s
        if not self._assignments_enabled:
            return None
        for layer, key in (("skill", skill), ("agent", agent_key), ("slot", slot)):
            value = self._assignment_value(layer, key)
            if not value:
                continue
            if value.lower() in _VALID_TIERS:
                final = self.resolve(value.lower(), signals=signals)
                # resolve() stamped telemetry; overlay the assignment origin.
                prior = _routing_decision_var.get()
                self._record_telemetry(
                    tier_requested="",
                    tier_resolved=prior.tier_resolved if prior else value.lower(),
                    rule_name=prior.rule_name if prior else "",
                    model_name=final, assignment_layer=layer, slot=slot or "",
                )
            else:
                final = self._ensure_prefix(value)
                self._record_telemetry(
                    tier_requested="", tier_resolved="", rule_name="",
                    model_name=final, assignment_layer=layer, slot=slot or "",
                )
            return self._apply_capability_fallback(final, slot)
        return None

    def assignments_snapshot(self) -> dict[str, Any]:
        """Read-only view of the loaded free-model assignment map (for the
        UI/CLI ``GET /api/llm/assignments``). Returns the master flag + each
        layer's map. Never mutates; safe to call any time."""
        self.maybe_hot_reload()  # cross-process: reflect an assignment edit within ~5s
        return {
            "enabled": self._assignments_enabled,
            "slots": dict(self._assignments.get("slots", {})),
            "agents": dict(self._assignments.get("agents", {})),
            "skills": dict(self._assignments.get("skills", {})),
            "workflows": dict(self._assignments.get("workflows", {})),
            "fallbacks": dict(self._assignments.get("fallbacks", {})),
        }

    def slot_requirements(self) -> dict[str, list[str]]:
        """Read-only view of the per-slot capability-requirement map (the
        strategy behind the H5 gate). ``{slot: [capability, ...]}``."""
        return {k: list(v) for k, v in self._slot_requirements.items()}

    def tool_critical_slots(self) -> list[str]:
        """Read-only view of the tool-critical slot list (the H5 block tier)."""
        return sorted(self._tool_critical_slots)

    def _cap_target(self, value: str) -> tuple[str, dict[str, Any]]:
        """Map an assignment value to a (display_label, capability-query kwargs)
        pair. A tier name queries by tier; a concrete model queries by model."""
        if value.lower() in _VALID_TIERS:
            return f"tier:{value.lower()}", {"tier": value.lower()}
        label = self._ensure_prefix(value)
        return label, {"model": label}

    def _value_has_capability(self, value: str, cap: str) -> bool:
        """True if the model/tier ``value`` reliably supports ``cap``."""
        v = str(value or "").strip()
        if not v or v.lower() in ("auto", "inherit"):
            return False
        _label, check = self._cap_target(v)
        return self.capability_ok(cap, **check)

    def _resolve_fallback_entry(self, value: str) -> str:
        """Resolve a single ``fallbacks`` entry to a concrete model name.

        A tier name re-enters ``resolve()`` (profile/cost/hybrid routing); a
        concrete ``provider/model`` is returned prefixed verbatim. Mirrors
        ``_finalize_assignment`` minus the telemetry — fallback resolution is
        bookkeeping, not a routing decision the user explicitly picked."""
        v = str(value or "").strip()
        if v.lower() in _VALID_TIERS:
            return self.resolve(v.lower())
        return self._ensure_prefix(v)

    def fallback_models_for(self, slot: str | None) -> list[str]:
        """Resolved, de-duplicated runtime fallback chain for ``slot`` — the
        models a caller tries left->right when the primary call fails.

        Keyed by slot (the only layer ``fallbacks`` indexes). Empty when
        assignments are off, the slot is unset, or no chain is configured.
        ``auto``/``inherit`` entries are skipped. Pure read; never raises."""
        self.maybe_hot_reload()  # cross-process: pick up a fallback edit within ~5s
        out: list[str] = []
        if not self._assignments_enabled or not slot:
            return out
        try:
            raw = self._assignments.get("fallbacks", {}).get(str(slot)) or []
            seen: set[str] = set()
            for m in raw:
                if not isinstance(m, str):
                    continue
                v = m.strip()
                if not v or v.lower() in ("auto", "inherit"):
                    continue
                resolved = self._resolve_fallback_entry(v)
                if resolved and resolved not in seen:
                    seen.add(resolved)
                    out.append(resolved)
        except Exception:
            log.debug("ModelRouter.fallback_models_for raised", exc_info=True)
            return []
        return out

    def _apply_capability_fallback(self, model: str, slot: str | None) -> str:
        """Resolve-time capability fallback — closes the validate/runtime gap.

        When ``slot`` carries ``slot_requirements`` and the resolved ``model``
        lacks one but a ``fallbacks[slot]`` entry covers ALL of them, return
        that first fully-capable fallback instead. This makes runtime resolution
        agree with ``validate_assignments``, which already green-lights a slot
        whose chain covers the requirement. No-op when assignments are off, the
        slot has no requirements, the primary is already capable, or no fallback
        covers every requirement (H5 has already warned in that case). Never
        raises — degrades to the primary on any error."""
        try:
            if not self._assignments_enabled or not slot:
                return model
            reqs = self._slot_requirements.get(str(slot))
            if not reqs:
                return model
            if all(self.capability_ok(c, model=model) for c in reqs):
                return model
            for fb in self.fallback_models_for(slot):
                if fb != model and all(self.capability_ok(c, model=fb) for c in reqs):
                    log.info(
                        "ModelRouter: slot %r primary %r lacks %s — using capable fallback %r",
                        slot, model, reqs, fb,
                    )
                    return fb
            return model
        except Exception:
            log.debug("ModelRouter._apply_capability_fallback raised", exc_info=True)
            return model

    def validate_assignments(
        self, assignments: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """H5 — flag slot assignments whose model lacks a required capability.

        For every slot named in ``slot_requirements`` (from assignments.yaml),
        check that the model the slot is assigned to — OR any model in that
        slot's ``fallbacks`` chain — supports each required capability. Returns
        a list of warning dicts (empty when satisfied); each is::

            {layer, key, model, capability, level, blocking, message}

        ``blocking`` is True when the slot is in ``tool_critical_slots`` (the
        save-gate rejects those — silently degrading ingest/compile poisons
        knowledge); other slots only warn + soft-degrade. A requirement that a
        ``fallbacks`` entry covers produces NO warning.

        ``assignments`` may be a PROPOSED map — ``{slot: value}``, ``{"slots":
        {...}}``, or ``{"slots": ..., "fallbacks": ...}`` — so the PUT save-gate
        validates the pending edit before committing it; ``None`` validates the
        loaded map. ``auto``/``inherit``/empty is never flagged. Pure read,
        never raises.
        """
        try:
            if assignments is not None:
                slots = assignments.get("slots") if "slots" in assignments else assignments
                fallbacks = assignments.get("fallbacks") if isinstance(assignments, dict) else None
                if fallbacks is None:
                    # Proposed slots-only edit: fall back to the loaded chains.
                    fallbacks = self._assignments.get("fallbacks", {})
            else:
                slots = self._assignments.get("slots", {})
                fallbacks = self._assignments.get("fallbacks", {})
            if not isinstance(slots, dict):
                return []
            if not isinstance(fallbacks, dict):
                fallbacks = {}
            warnings: list[dict[str, Any]] = []
            for slot, value in slots.items():
                reqs = self._slot_requirements.get(str(slot))
                if not reqs:
                    continue
                sval = str(value or "").strip()
                if not sval or sval.lower() in ("auto", "inherit"):
                    continue
                chain = [str(m) for m in (fallbacks.get(str(slot)) or []) if isinstance(m, str)]
                model_label, primary_check = self._cap_target(sval)
                for cap in reqs:
                    # Covered if the primary OR any fallback in the chain has it.
                    if self.capability_ok(cap, **primary_check):
                        continue
                    if any(self._value_has_capability(m, cap) for m in chain):
                        continue
                    level = self.capability(cap, **primary_check)
                    blocking = str(slot) in self._tool_critical_slots
                    warnings.append({
                        "layer": "slot",
                        "key": str(slot),
                        "model": model_label,
                        "capability": cap,
                        "level": level if isinstance(level, str) else str(level),
                        "blocking": blocking,
                        "message": (
                            f"Slot '{slot}' -> {model_label}: {cap} is '{level}'. "
                            f"This slot needs reliable {cap}."
                            + (" Rejected — tool-critical slot." if blocking else "")
                        ),
                    })
            return warnings
        except Exception:
            log.debug("ModelRouter.validate_assignments raised", exc_info=True)
            return []

    def referenced_local_models(self) -> set[str]:
        """Set of ``ollama/*`` models referenced ANYWHERE in the assignment map
        (slots / agents / skills / fallbacks). Empty when assignments are
        disabled. The H2 keep-warm loop pins every assigned local model — not
        just the active one — so a secondary doesn't cold-start on first use.
        Tier names, cloud models, and ``auto`` are excluded."""
        self.maybe_hot_reload()  # cross-process: keep-warm picks up new local assignments
        out: set[str] = set()
        if not self._assignments_enabled:
            return out

        def _add(v: Any) -> None:
            if not isinstance(v, str):
                return
            value = v.strip()
            if not value or value.lower() in (*_VALID_TIERS, "auto", "inherit"):
                return
            model = self._ensure_prefix(value)
            if model.startswith("ollama/"):
                out.add(model)

        for layer in ("slots", "agents", "skills", "workflows"):
            block = self._assignments.get(layer, {})
            if isinstance(block, dict):
                for v in block.values():
                    _add(v)
        fb = self._assignments.get("fallbacks", {})
        if isinstance(fb, dict):
            for chain in fb.values():
                if isinstance(chain, (list, tuple)):
                    for v in chain:
                        _add(v)
        return out

    def _record_telemetry(
        self, *, tier_requested: str, tier_resolved: str,
        rule_name: str, model_name: str,
        assignment_layer: str = "", slot: str = "",
    ) -> None:
        """Write the routing decision into the contextvar so downstream
        observability can persist it. Never raises — telemetry failure
        MUST NOT prevent a resolve(). Same fail-soft posture as cost_routing.
        """
        try:
            _set_routing_decision(RoutingDecision(
                tier_requested=tier_requested,
                tier_resolved=tier_resolved,
                rule_name=rule_name,
                model_name=model_name,
                assignment_layer=assignment_layer,
                slot=slot,
            ))
        except Exception:
            log.debug("ModelRouter._record_telemetry: contextvar set failed",
                      exc_info=True)

    def tool_round_max_tokens(self, model: str | None) -> int | None:
        """The output ceiling for a round in which the model may call tools,
        or ``None`` to keep the provider's default.

        A tool argument can be a whole document, and for a reasoning model
        the ceiling also pays for the THINKING that precedes the first
        character of the call — so 4,096 cut ``create_document`` off 199
        characters in (2026-09-18, gpt-5.6-terra). A ceiling is not an
        allocation: a round that needs 300 tokens spends 300. The number is
        strategy (models.yaml ``tool_round_output``); this only reads it and
        clamps it to the model's own maximum when litellm knows one, because
        a provider refuses a request above that. Local models are left
        alone: their ``max_tokens`` also sizes ``num_ctx``.
        """
        cfg = getattr(self, "_tool_round_output", None) or {}
        if not cfg or self.is_local_model(model):
            return None
        try:
            wanted = int(cfg.get("cloud_max_tokens", 0) or 0)
        except (TypeError, ValueError):
            return None
        if wanted <= 0:
            return None
        try:
            import litellm  # noqa: PLC0415

            known = (litellm.get_model_info(model or "") or {}).get("max_output_tokens")
            if isinstance(known, int) and 0 < known < wanted:
                return known
        except Exception:  # noqa: BLE001 — an unknown model has no limit to clamp to
            pass
        return wanted

    def _ensure_prefix(self, model: str, *, provider: str | None = None) -> str:
        """Normalize selections using configured local identities, without I/O.

        Explicit prefixes and provider-scoped profile entries are authoritative.
        Free selections (assignments, overrides and settings defaults) recognize
        local tier names and catalog families before falling back to the active
        provider. Unknown/custom names need ``ollama/`` unless configured locally;
        a slash alone cannot distinguish an Ollama namespace from a provider.
        """
        model = model.strip()
        if "/" in model:
            return model
        if provider is None:
            local_profile = self._profiles.get("local") or {}
            local_tiers = local_profile.get("ollama") if isinstance(local_profile, dict) else {}
            configured_local = isinstance(local_tiers, dict) and any(
                isinstance(value, str) and value.removeprefix("ollama/") == model
                for value in local_tiers.values()
            )
            families = self._capabilities.get("local_models") or {}
            known_family = isinstance(families, dict) and any(
                isinstance(family, str) and family and family != "_default"
                and model.startswith(family) and isinstance(block, dict)
                for family, block in families.items()
            )
            provider = "ollama" if configured_local or known_family else self._provider
        return f"{provider}/{model}"

    def _ensure_ollama_prefix(self, model: str) -> str:
        """Ensure a routed-to-local model gets the ollama/ prefix LiteLLM needs."""
        if "/" in model:
            return model
        return f"ollama/{model}"

    def _apply_cost_routing(
        self, requested_tier: str, signals: dict[str, Any],
    ) -> tuple[str, str]:
        """P4.3 — evaluate cost-routing rules against ``signals`` and
        return ``(tier, rule_name)``.

        ``rule_name`` is the name of the first matching rule (or empty
        string when no rule fired). Callers use it for telemetry — see
        ``RoutingDecision``. The tier is the override when a rule
        matched, else the caller's requested tier unchanged.

        Fail-soft at every boundary: missing config block, empty rules,
        missing signals, malformed rule, predicate evaluation exception
        → return ``(requested_tier, "")`` unchanged. The router NEVER
        raises because of cost routing.
        """
        if not self._cost_routing_enabled or not self._cost_routing_rules:
            return requested_tier, ""
        if not isinstance(signals, dict) or not signals:
            return requested_tier, ""
        try:
            for rule in self._cost_routing_rules:
                when = rule.get("when", {})
                if not isinstance(when, dict):
                    continue
                if self._rule_matches(when, signals):
                    override = str(rule.get("override_tier", "")).lower()
                    if override in _VALID_TIERS:
                        return override, str(rule.get("name", ""))
                    # Unknown tier in YAML → ignore this rule, try next.
                    continue
        except Exception:
            log.debug("ModelRouter._apply_cost_routing: rule eval raised",
                      exc_info=True)
            return requested_tier, ""
        return requested_tier, ""

    @staticmethod
    def _rule_matches(when: dict[str, Any], signals: dict[str, Any]) -> bool:
        """Pure-function predicate evaluator. All conditions in ``when``
        are ANDed; rule matches iff every predicate returns True.

        Predicate grammar:

            field           — equality (string / bool / number)
            field_lt: N     — signals[field] < N
            field_lte: N    — signals[field] <= N
            field_gt: N     — signals[field] > N
            field_gte: N    — signals[field] >= N
            field_eq: V     — signals[field] == V
            field_ne: V     — signals[field] != V
            field_in: [..]  — signals[field] in list

        Missing signal field → predicate fails (False), entire rule
        fails — caller's tier preserved. This is the safe default:
        a rule that depends on a signal the caller didn't compute
        SHOULDN'T fire.
        """
        for key, expected in when.items():
            field, op = ModelRouter._split_predicate_key(str(key))
            if field not in signals:
                return False
            actual = signals[field]
            if op == "":
                # Bare field key → equality.
                if actual != expected:
                    return False
                continue
            if not ModelRouter._eval_predicate(op, actual, expected):
                return False
        return True

    @staticmethod
    def _split_predicate_key(key: str) -> tuple[str, str]:
        """Split ``field_<op>`` into ``(field, op)``. Bare ``field`` keys
        (no recognised suffix) return ``(field, "")`` — equality."""
        for op in _RULE_OPS:
            suffix = f"_{op}"
            if key.endswith(suffix) and len(key) > len(suffix):
                return key[: -len(suffix)], op
        return key, ""

    @staticmethod
    def _eval_predicate(op: str, actual: Any, expected: Any) -> bool:
        """Evaluate one predicate. Returns False on type mismatch rather
        than raising — a YAML author who writes ``input_chars_lt: "500"``
        (string instead of int) gets False, not a crash. Same posture
        as the rest of the router."""
        try:
            if op == "eq":
                return actual == expected
            if op == "ne":
                return actual != expected
            if op == "in":
                return actual in expected if isinstance(expected, (list, tuple, set)) else False
            # Numeric ops require coercion.
            a = float(actual)
            e = float(expected)
            if op == "lt":
                return a < e
            if op == "lte":
                return a <= e
            if op == "gt":
                return a > e
            if op == "gte":
                return a >= e
        except (TypeError, ValueError):
            return False
        return False

    def _lookup_local_model(self, tier: str) -> str:
        """Read profiles.local.ollama.<tier> from the loaded YAML.

        Returns "" when no model is mapped to that tier. Used by the
        hybrid-routing path to find the local model that should answer
        a routed cloud-tier call.
        """
        local_profile = self._profiles.get("local", {})
        ollama_block = local_profile.get("ollama", {}) if isinstance(local_profile, dict) else {}
        return str(ollama_block.get(tier, "")) if isinstance(ollama_block, dict) else ""

    def _hybrid_local_model(self, tier: str) -> str:
        """Tag to run for a tier that hybrid routing is sending to Ollama.

        The profile tag wins when that tag is installed, so fast and capable
        keep sharing the warm model. If that tag is absent and Ollama listed
        other models, the chat Auto pick is used so the call does not name a
        tag that is not installed. An empty tag probe keeps the profile tag:
        a reachability-only caller, and a probe that failed open, still have
        a model name. The caller decides whether Ollama is reachable.
        """
        mapped = self._lookup_local_model(tier)
        tags = self.installed_ollama_tags()
        if not tags:
            return mapped
        bare_mapped = bare_ollama_tag(mapped)
        usable = {bare_ollama_tag(name) for name in tags}
        if bare_mapped and bare_mapped in usable:
            return bare_mapped
        picked = pick_free_chat_model(tags, self._free_models, self._local_capable_tag())
        if picked:
            return bare_ollama_tag(picked)
        return mapped

    def _local_reachable_cached(self) -> bool:
        """Probe the local Ollama stack with a TTL cache.

        Returns the cached verdict if probed within `_LOCAL_REACHABLE_TTL_SECONDS`,
        otherwise re-probes /api/tags. Failures (Ollama down / not installed)
        return False — a missing local stack must NEVER raise here, the
        caller will fall through to the cloud path.
        """
        import time
        now = time.monotonic()
        if (
            self._local_reachable is not None
            and (now - self._local_reachable_at) < self._LOCAL_REACHABLE_TTL_SECONDS
        ):
            return self._local_reachable

        try:
            import httpx
            with httpx.Client(timeout=2.0) as client:
                r = client.get(f"{OLLAMA_BASE}/api/tags")
                self._local_reachable = r.status_code == 200
        except Exception:
            self._local_reachable = False
        self._local_reachable_at = now
        return self._local_reachable

    def invalidate_local_cache(self) -> None:
        """Forget the cached reachability verdict.

        Call this when Ollama state changes (model installed, daemon
        started/stopped) so the next resolve() re-probes immediately.
        """
        self._local_reachable = None
        self._local_reachable_at = 0.0
        self._installed_tags = None
        self._installed_tags_at = 0.0

    def installed_ollama_tags(self) -> set[str]:
        """Bare tags reported by Ollama ``/api/tags``. Empty when it is down.

        Never raises. Cached for the same 30s as the reachability probe.
        """
        import time

        now = time.monotonic()
        if (
            self._installed_tags is not None
            and (now - self._installed_tags_at) < self._LOCAL_REACHABLE_TTL_SECONDS
        ):
            return set(self._installed_tags)
        names: set[str] = set()
        try:
            import httpx

            with httpx.Client(timeout=3.0) as client:
                response = client.get(f"{OLLAMA_BASE}/api/tags")
                if response.status_code == 200:
                    for row in response.json().get("models") or []:
                        if isinstance(row, dict):
                            tag = bare_ollama_tag(str(row.get("name") or ""))
                            if tag:
                                names.add(tag)
        except Exception:
            names = set()
        self._installed_tags = names
        self._installed_tags_at = now
        return set(names)

    def _local_capable_tag(self) -> str:
        local = self._profiles.get("local") or {}
        ollama = local.get("ollama") if isinstance(local, dict) else {}
        if not isinstance(ollama, dict):
            return ""
        return str(ollama.get("capable") or "")

    def chat_routing_snapshot(self) -> dict[str, Any]:
        """What Auto may use right now, without calling a paid model.

        ``free_default`` is ``ollama/<tag>`` when a free model is installed,
        else ``""``. ``installed`` is the bare tag list. ``suggest_pull`` is
        the command to show when nothing is installed.
        """
        tags = self.installed_ollama_tags()
        free = pick_free_chat_model(tags, self._free_models, self._local_capable_tag())
        return {
            "free_default": free or "",
            "installed": sorted(tags),
            "suggest_pull": suggest_pull(self._free_models),
        }

    def catalog_for_installed(self, installed_names: list[str]) -> dict[str, Any]:
        """Picker rows for one already-probed tag list. Does not touch the network."""
        rows = merge_local_rows(installed_names, self._free_models)
        auto = pick_free_chat_model(
            installed_names, self._free_models, self._local_capable_tag(),
        )
        return {
            "local_rows": rows,
            "auto_model": auto,
            "suggest_pull": suggest_pull(self._free_models),
        }

    def explain(
        self,
        model_tier: str | None = None,
        *,
        prefer_local: bool = False,
        force_cloud: bool = False,
    ) -> dict[str, Any]:
        """Pure read — describe what resolve() would return and why.

        Used by the /api/llm/local-stack endpoint and by tests to verify
        the routing decision without firing the LLM call. Never mutates
        cache state — calls _local_reachable_cached only if needed.
        """
        tier = (model_tier or _DEFAULT_TIER).lower()
        out: dict[str, Any] = {
            "tier": tier,
            "mode": self._mode,
            "prefer_local": bool(prefer_local),
            "force_cloud": bool(force_cloud),
            "hybrid_tiers": sorted(self._cloud_use_local_for_tiers),
            "honor_prefer_local": self._honor_prefer_local,
        }
        if self._mode == "cloud" and not force_cloud:
            should_route_local = (
                tier in self._cloud_use_local_for_tiers
                or (prefer_local and self._honor_prefer_local)
            )
            if should_route_local:
                reachable = self._local_reachable_cached()
                local_model = self._hybrid_local_model(tier) if reachable else ""
                if local_model and reachable:
                    out["routed_to"] = "local"
                    out["model"] = self._ensure_ollama_prefix(local_model)
                    out["reason"] = (
                        "tier in cloud_use_local_for_tiers"
                        if tier in self._cloud_use_local_for_tiers
                        else "prefer_local + honor_prefer_local"
                    )
                    return out
                out["model"] = self.resolve(model_tier, force_cloud=True)
                out["routed_to"] = "local" if out["model"].startswith("ollama/") else "cloud"
                mapped = self._lookup_local_model(tier)
                out["reason"] = (
                    "local stack unreachable"
                    if not reachable
                    else "no local model mapped to tier"
                    if not mapped
                    else "no free model installed"
                )
                return out
        out["model"] = self.resolve(model_tier, force_cloud=self._mode == "cloud")
        out["routed_to"] = "local" if out["model"].startswith("ollama/") else "cloud"
        out["reason"] = "force_cloud" if force_cloud else "tier not in hybrid list"
        return out

    def explain_for_agent(
        self, agent_key: str, model_tier: str | None = None,
    ) -> dict[str, Any]:
        """Pure read — what model a dispatch to this agent would use, and why.

        Mirrors the orchestrator dispatch path (``resolve_for(tier,
        agent_key=…)``) without firing an LLM call: the per-agent assignment
        layer is consulted first, then the tier/profile default via
        ``explain()``. Powers the agent roster / per-module agent cards, so
        the user sees the SAME resolution the next dispatch will get.

        ``assigned`` is the raw assignment value ("" = auto/unset — the agent
        inherits its tier default). ``reason`` is a stable machine-readable
        code the UI translates; the tier-default codes come verbatim from
        ``explain()``.
        """
        self.maybe_hot_reload()  # cross-process: pick up an assignment edit within ~5s
        tier = ((model_tier or _DEFAULT_TIER) or "").lower()
        assigned = (
            self._assignment_value("agent", agent_key)
            if self._assignments_enabled
            else ""
        )
        out: dict[str, Any] = {
            "agent_key": agent_key,
            "tier": tier,
            "assigned": assigned,
            "assignments_enabled": self._assignments_enabled,
        }
        if assigned and assigned.lower() not in _VALID_TIERS:
            # Concrete pinned model — returned verbatim by resolve_for, so
            # report it verbatim here (no cost-routing, no hybrid rerouting).
            model = self._ensure_prefix(assigned)
            out["model"] = model
            out["routed_to"] = "local" if model.startswith("ollama/") else "cloud"
            out["reason"] = "agent assignment (pinned model)"
            return out
        if assigned:
            # Tier-valued assignment — re-enters resolve(), so explain that tier.
            base = self.explain(assigned.lower())
            out.update(
                model=base["model"], routed_to=base["routed_to"],
                reason=f"agent assignment → tier '{assigned.lower()}': {base['reason']}",
            )
            return out
        base = self.explain(tier)
        out.update(
            model=base["model"], routed_to=base["routed_to"], reason=base["reason"],
        )
        return out

    @property
    def profile(self) -> str:
        return self._profile

    @profile.setter
    def profile(self, value: str) -> None:
        self._profile = value

    def get_profile_summary(self) -> dict[str, str]:
        """Get the model assignments for the current profile."""
        profile_data = self._profiles.get(self._profile, {})
        provider_data = profile_data.get(self._provider, {})
        return dict(provider_data)

    # ----- capability matrix ---------------------------------------------
    #
    # Entry points for "does this tier/model support X?" queries. Callers
    # should check BEFORE assuming a feature works. The goal is to make
    # "cloud-only" features explicit and to prevent silent degradation on
    # local mode (journal_today regression of 2026-04-18).

    def capability(
        self,
        name: str,
        *,
        tier: str | None = None,
        model: str | None = None,
    ) -> Any:
        """Return the declared capability level for a tier or local model.

        Args:
            name: capability name — e.g. ``tool_calling``, ``json_mode``,
                ``vision``, ``streaming``, ``ctx_window``.
            tier: cloud-mode tier (``reasoning``/``capable``/``fast``).
                Defaults to the default tier.
            model: local-mode Ollama model name (e.g. ``qwen2.5:14b``).
                If provided, ``tier`` is ignored and capability is looked
                up in ``local_models`` by longest-prefix family match.

        Returns:
            For binary caps: ``"reliable"`` / ``"patched"`` / ``"unreliable"``
            / ``"unavailable"`` / ``"unknown"``. For ``ctx_window``: an int.
            Never raises — an unknown name returns ``"unknown"`` (or 0 for
            numeric caps) so callers can treat it as "do not rely on this."
        """
        table = self._lookup_capability_table(tier=tier, model=model)
        if name not in table:
            # ctx_window has a numeric default; everything else is a string
            if name == "ctx_window":
                return 0
            return "unknown"
        return table[name]

    def capability_ok(
        self,
        name: str,
        *,
        tier: str | None = None,
        model: str | None = None,
    ) -> bool:
        """True if the capability level indicates the feature works.

        "Works" means either ``reliable`` (direct support) or ``patched``
        (works via skill/prompt support such as local-intents). Anything
        else — ``unreliable`` / ``unavailable`` / ``unknown`` — returns
        False and callers must have a fallback or degrade explicitly.
        """
        level = self.capability(name, tier=tier, model=model)
        return isinstance(level, str) and level in CAPABILITY_OK_LEVELS

    def context_window(
        self,
        *,
        tier: str | None = None,
        model: str | None = None,
    ) -> int:
        """Return the declared context window in tokens (0 if unknown)."""
        raw = self.capability("ctx_window", tier=tier, model=model)
        try:
            return int(raw)
        except (TypeError, ValueError):
            return 0

    @staticmethod
    def is_local_model(model: str | None) -> bool:
        """True for a model served by a local Ollama.

        The same test ``_lookup_capability_table`` uses to pick the
        ``local_models`` block: a bare name or an ``ollama/``-prefixed one.
        """
        if not model:
            return False
        name = str(model)
        return name.startswith("ollama/") or "/" not in name

    def prompt_profile_for(
        self,
        model: str | None = None,
        *,
        tier: str | None = None,
    ) -> dict[str, bool]:
        """Prompt-assembly profile for a RESOLVED model/tier (H1).

        Returns ``{"condensed": bool, "include_tools": bool}``.

        ``include_tools`` is keyed on the model's ``tool_calling`` capability:
        reliable and patched models get definitions, local or not. Patched
        models use the bounded schema and protocol-recovery path. Removing
        their tools made cloud Auto silently become a text-only chat when it
        selected a local model, bypassing that supported guarded path.

        ``condensed`` is keyed on WHERE the model runs, and this is the half
        that was wrong until 2026-09-11. The two were inverses of one
        predicate, so a local model with ``tool_calling: reliable`` was handed
        the FULL prompt — and the full prompt is ~128,000 characters (~32k
        tokens). Measured on a 16GB box: Ollama truncated it to the resident
        context (``prompt_eval`` 2050 of ~32000, with a marker planted at the
        START of the system prompt never reaching the model), and at a 32768
        ``num_ctx`` a 36B MoE spills past the GPU so prefill runs on the CPU
        until the request timeout expires. The symptom the owner saw was "the
        model returned nothing" for even trivial questions.

        `tool_calling` answers "can it emit a tool call?". It was also being
        asked "can it hold a 32k-token prompt?" — a different question whose
        answer, for anything served locally, is effectively no. Local serving
        is where context is scarce, so **every local model gets the condensed
        prompt**, and keeps its tools if it can use them. The docstring of the
        version this replaces already anticipated the two keys diverging.

        Never raises — an unknown model resolves to condensed + no-tools (the
        safe degrade).
        """
        level = self.capability("tool_calling", tier=tier, model=model)
        reliable = level == "reliable"
        return {
            "condensed": (not reliable) or self.is_local_model(model),
            "include_tools": level in CAPABILITY_OK_LEVELS,
        }

    def _lookup_capability_table(
        self,
        *,
        tier: str | None,
        model: str | None,
    ) -> dict[str, Any]:
        """Resolve the correct capability block for (tier) or (model).

        Model branch (free-model): a LOCAL model (a bare Ollama name or an
        ``ollama/``-prefixed one) uses the ``local_models`` family table
        exactly as before — this preserves the vision auto-route and every
        existing caller (which only ever pass bare local names). A CLOUD model
        ("provider/model" where provider != ollama) uses the new top-level
        ``models:`` block (longest-prefix), then a best-effort litellm registry
        lookup, then a conservative ``unknown`` default. Tier branch unchanged.
        """
        if model:
            model_s = str(model)
            if model_s.startswith("ollama/") or "/" not in model_s:
                # Local model — unchanged behavior (bare names + ollama/* both here).
                return self._local_family_block(model_s)
            # Cloud model — declared models: block wins, then litellm, then unknown.
            block = self._cloud_model_block(model_s)
            if block is not None:
                return block
            caps = self._litellm_model_caps(model_s)
            if caps is not None:
                return caps
            return self._models_default_block()

        profiles = self._capabilities.get("profiles") or {}
        if not isinstance(profiles, dict):
            return {}
        profile_block = profiles.get(self._profile) or {}
        if not isinstance(profile_block, dict):
            return {}
        resolved_tier = tier or _DEFAULT_TIER
        tier_block = profile_block.get(resolved_tier) or {}
        if isinstance(tier_block, dict):
            return tier_block
        return {}

    def _local_family_block(self, model: str) -> dict[str, Any]:
        """Longest-prefix lookup in ``local_models`` for an Ollama model.

        Unchanged from the pre-free-model inline logic — extracted so the
        cloud branch can call it for ``ollama/*`` while bare names keep working.
        Returns the family block, else ``_default``, else ``{}``.
        """
        families = self._capabilities.get("local_models") or {}
        if not isinstance(families, dict):
            return {}
        # Longest-prefix match — "qwen2.5:14b" matches "qwen2.5" before "_default".
        # Sorted descending by key length so a sub-family overrides its parent
        # when declared (e.g. "llama3.1" wins over "llama3" for "llama3.1:70b").
        # Strip an "ollama/" prefix first so "ollama/qwen2.5:14b" matches the
        # bare family keys, identical to how a bare "qwen2.5:14b" resolves.
        name = model[len("ollama/"):] if model.startswith("ollama/") else model
        for family in sorted(families.keys(), key=lambda k: -len(str(k))):
            if family == "_default":
                continue
            if name.startswith(str(family)):
                block = families.get(family)
                if isinstance(block, dict):
                    return block
        default_block = families.get("_default")
        return default_block if isinstance(default_block, dict) else {}

    def _cloud_model_block(self, model: str) -> dict[str, Any] | None:
        """Longest-prefix lookup in the top-level ``models:`` block for a cloud
        model. Returns the matched block, or None when no non-default key
        matches (so the caller can fall through to litellm + the unknown
        default). ``_default`` is handled by ``_models_default_block``."""
        models = self._capabilities.get("models") or {}
        if not isinstance(models, dict):
            return None
        for key in sorted(models.keys(), key=lambda k: -len(str(k))):
            if key == "_default":
                continue
            if model.startswith(str(key)):
                block = models.get(key)
                if isinstance(block, dict):
                    return block
        return None

    def _models_default_block(self) -> dict[str, Any]:
        """The conservative ``unknown`` default for an undeclared cloud model."""
        models = self._capabilities.get("models") or {}
        if isinstance(models, dict):
            default_block = models.get("_default")
            if isinstance(default_block, dict):
                return default_block
        return {}

    def _litellm_model_caps(self, model: str) -> dict[str, Any] | None:
        """Best-effort capability lookup from litellm's model registry for a
        cloud model NOT declared in capabilities.yaml. Cached per model
        (including negative results) so we never re-probe. Returns None on any
        failure — litellm missing, model unknown, malformed info — so the
        caller falls back to the conservative ``unknown`` default.
        """
        cache = self._litellm_caps_cache
        if model in cache:
            return cache[model]
        result: dict[str, Any] | None = None
        try:
            import litellm
            info = litellm.get_model_info(model)  # raises on unknown model
            if isinstance(info, dict) and info:
                result = {
                    "tool_calling": (
                        "reliable" if info.get("supports_function_calling") else "unavailable"
                    ),
                    "json_mode": (
                        "reliable" if info.get("supports_response_schema") else "unknown"
                    ),
                    "vision": "reliable" if info.get("supports_vision") else "unavailable",
                    "streaming": "reliable",
                    "ctx_window": int(
                        info.get("max_input_tokens") or info.get("max_tokens") or 0
                    ),
                }
        except Exception:
            result = None
        cache[model] = result
        return result
