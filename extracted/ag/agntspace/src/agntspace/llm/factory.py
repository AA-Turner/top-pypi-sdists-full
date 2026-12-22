"""Factory for creating LLM providers from settings.

Uses LiteLLM UniversalProvider — supports 100+ providers
through a single interface. No provider-specific code.
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator

from agntspace.infra.config import Settings
from agntspace.llm.base import LLMError, LLMProvider, LLMResponse, Message, StreamChunk
from agntspace.llm.ollama_discovery import OLLAMA_BASE, _parse_param_size
from agntspace.llm.provider import UniversalProvider

log = logging.getLogger(__name__)

_NO_KEY_MSG = (
    "No API key configured. Please go to Settings > LLM and enter your API key, "
    "or set the ANTHROPIC_API_KEY / OPENAI_API_KEY / GEMINI_API_KEY environment variable."
)


def _load_ollama_keep_alive(skills_dir: object | None) -> str | int:
    """Read ``ollama.keep_alive`` from ``models.yaml``.

    Returns ``"10m"`` (backward-compat default) on every failure path —
    missing skills_dir, missing models.yaml, missing key, malformed YAML.
    The LLM provider falls back to the same default so a corrupt config
    NEVER blocks LLM startup.

    Accepts strings (``"60m"``, ``"24h"``) or ints (``-1`` for indefinite,
    ``0`` for unload immediately) and passes through unchanged — Ollama
    parses the value on its side. Other types (list, dict, float, bool)
    fall back to the default defensively.
    """
    if skills_dir is None:
        return "10m"
    try:
        from pathlib import Path

        import yaml

        path = Path(str(skills_dir)) / "_meta" / "model-routing" / "config" / "models.yaml"
        if not path.exists():
            return "10m"
        with path.open("r", encoding="utf-8") as fh:
            data = yaml.safe_load(fh)
        if not isinstance(data, dict):
            return "10m"
        ollama_block = data.get("ollama")
        if not isinstance(ollama_block, dict):
            return "10m"
        value = ollama_block.get("keep_alive")
        if value is None:
            return "10m"
        # Accept str | int verbatim; reject bool (which Python considers
        # an int subtype but Ollama would mis-parse) + other types.
        if isinstance(value, bool):
            return "10m"
        if isinstance(value, (str, int)):
            return value
        return "10m"
    except Exception:
        log.debug("_load_ollama_keep_alive failed; using default 10m", exc_info=True)
        return "10m"


def _load_ollama_context_policy(skills_dir: object | None):
    """Read ``ollama.context`` from ``models.yaml`` (local context sizing).

    Any failure returns the built-in policy, the same values the shipped
    YAML carries, so a corrupt config never blocks LLM startup.
    """
    from agntspace.llm.ollama_context import DEFAULT_POLICY, load_context_policy

    if skills_dir is None:
        return DEFAULT_POLICY
    try:
        from pathlib import Path

        import yaml

        path = Path(str(skills_dir)) / "_meta" / "model-routing" / "config" / "models.yaml"
        if not path.exists():
            return DEFAULT_POLICY
        with path.open("r", encoding="utf-8") as fh:
            data = yaml.safe_load(fh)
        ollama_block = data.get("ollama") if isinstance(data, dict) else None
        if not isinstance(ollama_block, dict):
            return DEFAULT_POLICY
        return load_context_policy(ollama_block.get("context"))
    except Exception:
        log.debug("_load_ollama_context_policy failed; using defaults", exc_info=True)
        return DEFAULT_POLICY


def _load_ollama_readiness_policy(skills_dir: object | None):
    """Read ``ollama.readiness`` from ``models.yaml`` (load-before-ask and the
    first-response deadline, llm/ollama_readiness.py).

    Any failure returns the built-in policy, the same values the shipped
    YAML carries, so a corrupt config never blocks LLM startup.
    """
    from agntspace.llm.ollama_readiness import DEFAULT_READINESS, load_readiness_policy

    if skills_dir is None:
        return DEFAULT_READINESS
    try:
        from pathlib import Path

        import yaml

        path = Path(str(skills_dir)) / "_meta" / "model-routing" / "config" / "models.yaml"
        if not path.exists():
            return DEFAULT_READINESS
        with path.open("r", encoding="utf-8") as fh:
            data = yaml.safe_load(fh)
        ollama_block = data.get("ollama") if isinstance(data, dict) else None
        if not isinstance(ollama_block, dict):
            return DEFAULT_READINESS
        return load_readiness_policy(ollama_block.get("readiness"))
    except Exception:
        log.debug("_load_ollama_readiness_policy failed; using defaults", exc_info=True)
        return DEFAULT_READINESS


def _load_thinking_config(skills_dir: object | None) -> dict | None:
    """Read the ``thinking:`` block from ``models.yaml`` (Fable-era P1).

    Returns ``None`` on every failure path — missing skills_dir, missing
    models.yaml, missing/malformed block — which the provider treats as
    "legacy, no thinking" so a corrupt config NEVER blocks LLM startup.

    Expected shape: ``{"enabled": bool, "effort": str}``. Passed verbatim
    to ``UniversalProvider(thinking_config=...)``; the provider does the
    per-model capability gating + effort clamping (see
    ``provider._thinking_kwargs``).
    """
    if skills_dir is None:
        return None
    try:
        from pathlib import Path

        import yaml

        path = Path(str(skills_dir)) / "_meta" / "model-routing" / "config" / "models.yaml"
        if not path.exists():
            return None
        with path.open("r", encoding="utf-8") as fh:
            data = yaml.safe_load(fh)
        if not isinstance(data, dict):
            return None
        block = data.get("thinking")
        if not isinstance(block, dict):
            return None
        return block
    except Exception:
        log.debug("_load_thinking_config failed; thinking disabled", exc_info=True)
        return None


def _load_structured_outputs_config(skills_dir: object | None) -> dict | None:
    """Read the ``structured_outputs:`` block from ``models.yaml`` (Fable-era P2).

    Returns ``None`` on every failure path — missing skills_dir, missing
    models.yaml, missing/malformed block. NOTE the provider treats ``None``
    as ENABLED (deliberate asymmetry vs thinking — structured outputs is
    per-call opt-in via ``response_schema=``, so the YAML knob is purely
    the emergency kill switch; see ``UniversalProvider.__init__``).

    Expected shape: ``{"enabled": bool}``. Passed verbatim to
    ``UniversalProvider(structured_outputs_config=...)``; the provider does
    the per-model capability gating + schema sanitization (see
    ``provider._structured_output_format``).
    """
    if skills_dir is None:
        return None
    try:
        from pathlib import Path

        import yaml

        path = Path(str(skills_dir)) / "_meta" / "model-routing" / "config" / "models.yaml"
        if not path.exists():
            return None
        with path.open("r", encoding="utf-8") as fh:
            data = yaml.safe_load(fh)
        if not isinstance(data, dict):
            return None
        block = data.get("structured_outputs")
        if not isinstance(block, dict):
            return None
        return block
    except Exception:
        log.debug("_load_structured_outputs_config failed; defaulting to enabled", exc_info=True)
        return None


def _resolve_ollama_model(configured: str) -> str:
    """Resolve a user-configured Ollama model name against what's installed.

    Ollama accepts both tagged (llama3:latest) and untagged (llama3) names
    for some models, but many setups reject untagged names. If the configured
    name doesn't match any installed model exactly, try appending ":latest"
    or finding any installed variant with the same prefix.
    """
    try:
        import httpx
        r = httpx.get(f"{OLLAMA_BASE}/api/tags", timeout=2.0)
        if r.status_code != 200:
            return configured
        installed = {m["name"] for m in r.json().get("models", [])}
    except Exception:
        return configured

    if configured in installed:
        return configured
    with_latest = f"{configured}:latest"
    if with_latest in installed:
        log.info("Ollama model %s not found, using %s instead", configured, with_latest)
        return with_latest
    # Fallback: any installed model with the same base name
    base = configured.split(":")[0]
    for name in sorted(installed):
        if name.startswith(f"{base}:"):
            log.info("Ollama model %s not found, using %s instead", configured, name)
            return name
    log.warning("Ollama model %s not installed (available: %s)", configured, sorted(installed))
    return configured


# ── vision-model routing (2026-05-29) ─────────────────────────────────────
#
# When the active local chat model is text-only (qwen2.5, llama3, mistral),
# vision calls — receipt extraction, image analysis — would otherwise route
# to that blind model, which fabricates a structured refusal. These helpers
# resolve a vision-capable installed Ollama model so `complete_vision` can
# route image calls to it. Strategy lives in YAML (capabilities.yaml declares
# which families have vision; models.yaml `ollama.vision_model` picks the
# mode); the engine just routes. Local mode only — cloud default models
# are already vision-capable.
#
# CAPABILITY_OK levels mirror ModelRouter.CAPABILITY_OK_LEVELS — a family
# counts as vision-capable when its `vision` value is reliable or patched.
_VISION_OK_LEVELS = frozenset({"reliable", "patched"})


def _load_vision_capable_families(skills_dir: object | None) -> dict[str, int]:
    """Read capabilities.yaml ``local_models`` → ``{family: ctx_window}`` for
    families whose ``vision`` capability is reliable/patched.

    Used to (a) tell whether the active model is already vision-capable and
    (b) score installed candidates in ``auto`` mode (larger ctx_window wins).
    Returns ``{}`` on every failure path — missing skills_dir / file / key /
    malformed YAML — so a corrupt config disables routing rather than crashing.
    The ``_default`` catch-all is excluded (it never declares vision).
    """
    if skills_dir is None:
        return {}
    try:
        from pathlib import Path

        import yaml

        path = Path(str(skills_dir)) / "_meta" / "model-routing" / "config" / "capabilities.yaml"
        if not path.exists():
            return {}
        with path.open("r", encoding="utf-8") as fh:
            data = yaml.safe_load(fh)
        if not isinstance(data, dict):
            return {}
        local = data.get("local_models")
        if not isinstance(local, dict):
            return {}
        out: dict[str, int] = {}
        for family, caps in local.items():
            if family == "_default" or not isinstance(caps, dict):
                continue
            vision = str(caps.get("vision", "")).strip().lower()
            if vision in _VISION_OK_LEVELS:
                ctx = caps.get("ctx_window", 0)
                out[str(family)] = int(ctx) if isinstance(ctx, (int, float)) and not isinstance(ctx, bool) else 0
        return out
    except Exception:
        log.debug("_load_vision_capable_families failed; vision routing disabled", exc_info=True)
        return {}


def _best_vision_family(model_name: str, families: dict[str, int]) -> str:
    """Longest-prefix-match ``model_name`` (bare, no ``ollama/``) against the
    vision-capable family keys. Returns the matched family key, or ``""``.

    Mirrors ModelRouter._lookup_capability_table's longest-prefix resolution
    so the factory and the runtime capability matrix can't drift apart.
    ``gemma3:27b`` → ``gemma3``; ``qwen2.5:14b`` → ``""`` (no vision family).
    """
    name = model_name.split("/", 1)[-1]  # strip any ollama/ prefix
    best = ""
    for fam in families:
        if name.startswith(fam) and len(fam) > len(best):
            best = fam
    return best


def _resolve_vision_model_setting(skills_dir: object | None) -> str:
    """Read ``ollama.vision_model`` from models.yaml. Returns ``"auto"`` on
    every failure path (missing skills_dir / file / key / malformed)."""
    if skills_dir is None:
        return "auto"
    try:
        from pathlib import Path

        import yaml

        path = Path(str(skills_dir)) / "_meta" / "model-routing" / "config" / "models.yaml"
        if not path.exists():
            return "auto"
        with path.open("r", encoding="utf-8") as fh:
            data = yaml.safe_load(fh)
        if not isinstance(data, dict):
            return "auto"
        ollama_block = data.get("ollama")
        if not isinstance(ollama_block, dict):
            return "auto"
        value = ollama_block.get("vision_model")
        if isinstance(value, str) and value.strip():
            return value.strip()
        return "auto"
    except Exception:
        log.debug("_resolve_vision_model_setting failed; defaulting to auto", exc_info=True)
        return "auto"


def _installed_ollama_models() -> list[tuple[str, str]]:
    """Query Ollama ``/api/tags`` for installed models.

    Returns ``[(name, parameter_size)]`` tuples — ``parameter_size`` is the
    Ollama-reported size string (e.g. ``"27.4B"``, ``""`` when absent), used by
    ``auto`` mode to prefer the largest vision model. Returns ``[]`` on any
    failure (daemon down, timeout, malformed response).
    """
    try:
        import httpx

        r = httpx.get(f"{OLLAMA_BASE}/api/tags", timeout=2.0)
        if r.status_code != 200:
            return []
        out: list[tuple[str, str]] = []
        for m in r.json().get("models", []):
            if not isinstance(m, dict) or not m.get("name"):
                continue
            details = m.get("details") or {}
            param_size = details.get("parameter_size", "") if isinstance(details, dict) else ""
            out.append((str(m["name"]), str(param_size or "")))
        return out
    except Exception:
        return []


# Markers in Ollama's /api/show response that indicate a multimodal model.
# Used by the live-probe fallback for vision families not declared in
# capabilities.yaml (new multimodal models we haven't catalogued yet).
_VISION_FAMILY_MARKERS = frozenset({"clip", "mllama", "vision", "siglip"})  # arch:deterministic — Ollama /api/show multimodal-projector markers, not strategy


def _probe_ollama_vision_capable(name: str) -> bool:
    """Probe Ollama ``/api/show`` to detect whether a model is multimodal.

    Fallback for models whose family isn't declared vision-capable in
    capabilities.yaml — lets ``auto`` route to a brand-new multimodal model
    the matrix hasn't catalogued. Checks, in order:
      1. ``capabilities`` array contains ``"vision"`` (newer Ollama).
      2. ``details.families`` contains a known vision marker (clip/mllama/...).
      3. a ``projector_info`` / ``model_info`` vision projector is present.
    Returns ``False`` on any failure — the probe never blocks resolution.
    """
    try:
        import httpx

        r = httpx.post(f"{OLLAMA_BASE}/api/show", json={"name": name}, timeout=3.0)
        if r.status_code != 200:
            return False
        data = r.json()
        if not isinstance(data, dict):
            return False
        caps = data.get("capabilities")
        if isinstance(caps, list) and any(str(c).lower() == "vision" for c in caps):
            return True
        details = data.get("details") or {}
        fams = details.get("families") if isinstance(details, dict) else None
        if isinstance(fams, list) and any(str(f).lower() in _VISION_FAMILY_MARKERS for f in fams):
            return True
        if data.get("projector_info"):
            return True
        model_info = data.get("model_info") or {}
        if isinstance(model_info, dict) and any("vision" in str(k).lower() for k in model_info):
            return True
        return False
    except Exception:
        return False


def _ollama_reports_vision(name: str) -> bool | None:
    """Tri-state live probe of Ollama ``/api/show`` ``capabilities`` for ``name``.

    Unlike ``_probe_ollama_vision_capable`` (a binary "is it multimodal?" used
    to DISCOVER uncatalogued vision models), this is used to DEMOTE a catalogued
    family member whose installed tag is actually text-only:

      ``True``  — ``capabilities`` array contains ``"vision"`` (definitely
                  multimodal on this installed tag).
      ``False`` — ``capabilities`` array present but lacks ``"vision"``
                  (definitely completion-only — e.g. a text-only ``gemma3:4b``
                  quant even though capabilities.yaml declares the gemma3
                  family vision-capable; the static matrix over-declares).
      ``None``  — inconclusive: no ``capabilities`` key (older Ollama), daemon
                  unreachable, non-200, malformed. Callers MUST NOT demote on
                  ``None`` — preserve prior behaviour when we genuinely can't
                  tell, so a probe outage never disables a working model.

    Deliberately checks ONLY the authoritative ``capabilities`` array — the
    family-marker / projector heuristics in ``_probe_ollama_vision_capable``
    are fine for a positive "yes it's vision" signal but too loose to justify
    DEMOTING a model. Never raises.
    """
    try:
        import httpx

        r = httpx.post(f"{OLLAMA_BASE}/api/show", json={"name": name}, timeout=3.0)
        if r.status_code != 200:
            return None
        data = r.json()
        if not isinstance(data, dict):
            return None
        caps = data.get("capabilities")
        if not isinstance(caps, list):
            return None
        return any(str(c).lower() == "vision" for c in caps)
    except Exception:
        return None


def _demote_non_vision_candidates(
    candidates: list[tuple[int, float, str]],
) -> list[tuple[int, float, str]]:
    """Drop vision candidates the live Ollama probe EXPLICITLY reports as
    text-only, keeping the rest in their original order for the caller to sort.

    Why: capabilities.yaml declares per-FAMILY (``gemma3 vision: reliable``),
    but the installed TAG can be a completion-only quant — trusting the static
    matrix then routes an image to a blind model and produces a hallucinated
    draft (the 2026-06-25 Plantagen failure: gemma3:4b auto-picked, returned
    a 2022 date + Moms/Netto swap). ``/api/show`` is the source of truth for
    what's actually installed.

    Returns trusted candidates (probe ``True``/``None``) when any exist;
    falls back to the demoted ones only when EVERY candidate is explicitly
    text-only (something beats nothing — the receipt path's OCR fallback +
    timeout catch a genuine blind-model failure, and returning an empty list
    would disable vision routing entirely on a probe false-negative).

    Probes only the handful of already-matched candidates (1–3 in practice),
    and only at boot / hot-swap / high-stakes re-read — never on a hot path.
    Degrade-safe: an inconclusive or failed probe (``None``) never demotes.

    Skips probing entirely when there's 0 or 1 candidate — demotion only
    matters when there's a CHOICE between vision models (a lone vision model is
    used regardless of the probe), so the single-model common case pays no
    HTTP probe.
    """
    if len(candidates) <= 1:
        return candidates
    trusted: list[tuple[int, float, str]] = []
    demoted: list[tuple[int, float, str]] = []
    for cand in candidates:
        if _ollama_reports_vision(cand[2]) is False:
            demoted.append(cand)
        else:
            trusted.append(cand)
    if trusted and demoted:
        log.info(
            "vision routing: demoted text-only model(s) %s below %s (live /api/show probe)",
            [c[2] for c in demoted], [c[2] for c in trusted],
        )
    return trusted or demoted


# Conservative q4-weight + KV/overhead VRAM estimate per billion params
# (qwen2.5:14b ≈ 9.8GB measured 9.0GB; gemma3:27b ≈ 18.9GB measured 17GB).
_VRAM_MB_PER_PARAM_B = 700  # arch:deterministic — q4 VRAM estimate, not strategy
# Leave room for the embedder (bge-m3 ~1.2GB) + slack so the vision model
# coexists with BOTH the chat model and embeddings without eviction.
_VISION_VRAM_HEADROOM_MB = 1800  # arch:deterministic — VRAM headroom, not strategy


def _gpu_total_vram_mb() -> int | None:
    """Total GPU VRAM in MB via nvidia-smi, or None when unavailable.

    Only the NVIDIA path is implemented — that's the common discrete-GPU case
    where loading an oversized vision model spills to CPU AND evicts the chat
    model (the dominant local-mode latency cause on a ~16GB GPU). Mac unified
    memory / AMD / no-nvidia-smi return None → callers keep prior behaviour.
    """
    try:
        import subprocess

        from agntspace.infra.process_flags import no_window_kwargs

        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"],
            capture_output=True,
            text=True,
            timeout=5,
            **no_window_kwargs(),  # no console flash on the headless pythonw daemon
        )
        if out.returncode != 0 or not out.stdout.strip():
            return None
        return int(out.stdout.strip().splitlines()[0].strip())
    except Exception:
        return None


def _estimate_model_vram_mb(param_b: float) -> int:
    """Rough resident-VRAM estimate (MB) for a model of ``param_b`` billions."""
    return int(param_b * _VRAM_MB_PER_PARAM_B)


def _resolve_ollama_vision_model(skills_dir: object | None, active_model: str) -> str | None:
    """Resolve which Ollama model vision calls should route to.

    ``active_model``: the resolved active model WITHOUT the ``ollama/`` prefix
                      (e.g. ``"qwen2.5:14b"``).

    Returns ``"ollama/<model>"`` to route image calls to, or ``None`` when no
    routing is needed:
      - ``vision_model: off``          → None (never route).
      - active model already vision-capable → None (it handles images itself).
      - forced model not installed     → None (logged; falls back to active).
      - ``auto`` + no vision model installed → None (agent reports a
        structured failure — honest, not silent).

    In ``auto`` mode the best-scoring installed vision-capable model wins
    (largest ctx_window first, then name for determinism).
    """
    setting = _resolve_vision_model_setting(skills_dir)
    if setting == "off":
        return None

    families = _load_vision_capable_families(skills_dir)

    # Active model already sees images? No routing needed.
    if _best_vision_family(active_model, families):
        return None

    installed = _installed_ollama_models()
    if not installed:
        return None
    names = [name for name, _ in installed]

    if setting != "auto":
        # Forced model — use it iff installed (exact, then prefix match).
        if setting in names:
            return f"ollama/{setting}"
        for name in names:
            if name.startswith(setting):
                return f"ollama/{name}"
        log.warning(
            "Configured ollama.vision_model %r is not installed — vision routing disabled "
            "(install it with `ollama pull %s` or set vision_model: auto)",
            setting, setting.split(":", 1)[0],
        )
        return None

    # auto: among installed vision-capable models, prefer the largest ctx_window
    # family, then the largest parameter count (better OCR on small print), then
    # name for determinism.
    candidates: list[tuple[int, float, str]] = []
    for name, param_size in installed:
        fam = _best_vision_family(name, families)
        if fam:
            candidates.append((families.get(fam, 0), _parse_param_size(param_size), name))
    if not candidates:
        # No catalogued vision family installed — fall back to a live /api/show
        # probe so a brand-new multimodal model (not yet in capabilities.yaml)
        # is still picked up. ctx_window is unknown from /api/show, so probed
        # candidates score 0 on ctx and rank by param size then name. Only
        # fires when YAML matched nothing, so the common case pays no probes.
        for name, param_size in installed:
            if _probe_ollama_vision_capable(name):
                candidates.append((0, _parse_param_size(param_size), name))
    if not candidates:
        return None
    # NOTE: the general auto path deliberately does NOT live-probe to demote
    # text-only tags — it's heavily VRAM-test-locked and lower-stakes (general
    # image analysis). The high-stakes receipt re-read uses
    # resolve_strongest_vision_model(), which DOES demote (see below). Receipts
    # also bypass auto entirely via the pinned ollama.receipt_vision_model.
    # VRAM-aware pick (NVIDIA discrete-GPU only). A vision model larger than
    # what fits ALONGSIDE the active chat model spills to CPU (very slow) AND
    # evicts the chat model — e.g. gemma3:27b (~18GB) on a 16GB GPU evicts
    # qwen2.5:14b (~10GB), so the next voice turn is cold + contended. Prefer
    # the LARGEST vision model that fits beside the chat model; fall back to
    # the SMALLEST installed vision model when none fit (least eviction
    # damage). When VRAM can't be determined (Mac/AMD/no nvidia-smi), keep the
    # prior largest-first behaviour — those setups rarely over-subscribe.
    total_vram = _gpu_total_vram_mb()
    if total_vram:
        chat_param = 0.0
        for nm, ps in installed:
            if nm == active_model:
                chat_param = _parse_param_size(ps)
                break
        if chat_param == 0.0:  # no exact match — prefix (family) fallback
            chat_family = active_model.split(":", 1)[0]
            for nm, ps in installed:
                if nm.split(":", 1)[0] == chat_family:
                    chat_param = _parse_param_size(ps)
                    break
        budget = total_vram - _estimate_model_vram_mb(chat_param) - _VISION_VRAM_HEADROOM_MB
        fitting = [c for c in candidates if _estimate_model_vram_mb(c[1]) <= budget]
        if fitting:
            fitting.sort(key=lambda c: (-c[0], -c[1], c[2]))  # largest that fits
            chosen = fitting[0][2]
        else:
            candidates.sort(key=lambda c: (c[1], c[2]))  # smallest — least damage
            chosen = candidates[0][2]
        log.info(
            "vision auto: picked %s (gpu_vram=%dMB, chat≈%dMB, budget=%dMB)",
            chosen, total_vram, _estimate_model_vram_mb(chat_param), budget,
        )
        return f"ollama/{chosen}"
    candidates.sort(key=lambda c: (-c[0], -c[1], c[2]))
    return f"ollama/{candidates[0][2]}"


def resolve_strongest_vision_model(skills_dir: object | None) -> str | None:
    """Pick the STRONGEST installed Ollama vision model, ignoring VRAM budget.

    Unlike ``_resolve_ollama_vision_model`` (which picks the largest model that
    fits ALONGSIDE the chat model — favouring a small co-resident model so
    routine vision calls stay cheap), this returns the single largest installed
    vision-capable model regardless of whether it spills to CPU or evicts the
    chat model.

    Used for LOW-VOLUME, HIGH-STAKES re-reads — a troubled receipt whose cheap
    first-pass model misread a load-bearing summary field (total / VAT). There
    the accuracy of the strongest model is worth the one-off eviction/spill
    cost. Receipts are a few per day; the heavy model only fires on the ones
    the cheap pass got wrong.

    Returns ``"ollama/<model>"`` (largest ctx_window family, then largest
    parameter count for best OCR, then name for determinism) or ``None``
    (vision disabled via ``off`` / nothing installed / no vision-capable model
    / Ollama unreachable). Never raises.
    """
    try:
        if _resolve_vision_model_setting(skills_dir) == "off":
            return None
        installed = _installed_ollama_models()
        if not installed:
            return None
        families = _load_vision_capable_families(skills_dir)
        candidates: list[tuple[int, float, str]] = []
        for name, param_size in installed:
            fam = _best_vision_family(name, families)
            if fam:
                candidates.append(
                    (families.get(fam, 0), _parse_param_size(param_size), name),
                )
        if not candidates:
            # No catalogued family installed — live /api/show probe so a
            # brand-new multimodal model is still picked up (ctx_window
            # unknown → 0, ranks by param size then name).
            for name, param_size in installed:
                if _probe_ollama_vision_capable(name):
                    candidates.append((0, _parse_param_size(param_size), name))
        if not candidates:
            return None
        # Demote tags the live probe reports as text-only — the strongest
        # INSTALLED reader must actually be able to read images.
        candidates = _demote_non_vision_candidates(candidates)
        # Largest ctx_window, then largest param count, then name. NO VRAM
        # filter — the whole point is "use the best, accept the spill".
        candidates.sort(key=lambda c: (-c[0], -c[1], c[2]))
        chosen = candidates[0][2]
        log.info("strongest vision model for high-stakes re-read: ollama/%s", chosen)
        return f"ollama/{chosen}"
    except Exception:
        log.debug("resolve_strongest_vision_model failed", exc_info=True)
        return None


def _vision_unavailable_reason(
    skills_dir: object | None, active_model: str, resolved_vision_model: str | None
) -> str:
    """Return an actionable reason string when local vision is genuinely
    unavailable (active model is text-only AND nothing else can see images),
    or ``""`` when vision works or routing was deliberately disabled.

    Drives the VisionUnavailableError message so a user without a vision model
    gets "install one with `ollama pull gemma3`" instead of the blind model's
    fabricated "retake the photo" refusal. ``""`` for: routing resolved a model
    / setting is ``off`` (deliberate) / active model already handles vision.
    """
    if resolved_vision_model is not None:
        return ""  # routing works
    if _resolve_vision_model_setting(skills_dir) == "off":
        return ""  # user deliberately disabled — don't nag
    families = _load_vision_capable_families(skills_dir)
    if _best_vision_family(active_model, families):
        return ""  # active model sees images itself
    return (
        f"No vision-capable model is available — the active chat model ({active_model}) "
        "cannot read images, and no vision model is installed. Install one with "
        "`ollama pull gemma3` (and make sure Ollama is running), then retry."
    )


# Per-provider vision-capable cloud model. Used when the active cloud profile
# declares vision unavailable (e.g. economy) so image calls route to a model
# that can actually see them. Mirrors _PROVIDER_DEFAULTS but picks a
# vision-reliable model regardless of the cost profile.
_PROVIDER_VISION_DEFAULTS: dict[str, str] = {  # arch:deterministic — provider→vision-capable-model map, mirrors PROVIDER_CHAT_DEFAULTS; infrastructure not strategy
    "anthropic": "claude-sonnet-5-5",
    "openai": "gpt-5.6-terra",
    "gemini": "gemini-3.8-flash",
    "google": "gemini-3.8-flash",  # legacy alias for the gemini provider key
    "xai": "grok-4.7",
}

# Chat-model default per provider. 2026-10-03, owner-approved with the
# routing refresh: Sonnet 5 -> Sonnet 5.5 ($2/$10, cheaper), Gemini 3.5 ->
# 3.8 Flash, Grok 4.5 -> 4.7 (same price), and — approved separately the
# same day — OpenAI GPT-5.6 Terra -> GPT-6.1 Sol ($2/$10 vs $2.50/$15;
# plain, tool, streamed and streamed-tool calls all verified first). The
# OpenAI VISION default below stays Terra: only chat was asked for. The
# rest of this note is the 2026-07-14 reasoning. Sonnet 5 is the
# same price class as the prior Sonnet 4.6 default ($3/$15, intro $2/$10
# through 2026-08-31) and strictly better — the daily-driver chat model.
# GPT-5.6 Terra replaces GPT-5.5 as the OpenAI chat default: ≈GPT-5.5
# quality at half the price ($2.50/$15 vs $5/$30) — a cost CUT, never a
# silent raise. Grok 4.5 is xAI's recommended general/code model ($2/$6).
# Anthropic IDs are official ALIASES; never append date suffixes.
# Per-profile chat defaults (quality → Opus) are a deliberate non-change —
# they would silently raise users' chat cost.
#
# Module-level (not function-local) because two consumers need it:
# get_provider()'s profile→model resolution AND the POST /api/llm/cloud/test
# diagnostic, which must test the exact model a provider would chat with.
PROVIDER_CHAT_DEFAULTS: dict[str, str] = {  # arch:deterministic — provider→default-chat-model map; infrastructure not strategy
    "anthropic": "claude-sonnet-5-5",
    "openai": "gpt-6.1-sol",
    "gemini": "gemini-3.8-flash",
    "google": "gemini-3.8-flash",  # legacy alias for the gemini provider key
    "xai": "grok-4.7",
}


def _profile_tier_vision(skills_dir: object | None, profile: str, tier: str) -> str:
    """Read ``capabilities.yaml profiles.<profile>.<tier>.vision``. Returns
    ``""`` on any failure (treated as not-vision-capable by the caller)."""
    if skills_dir is None or not profile:
        return ""
    try:
        from pathlib import Path

        import yaml

        path = Path(str(skills_dir)) / "_meta" / "model-routing" / "config" / "capabilities.yaml"
        if not path.exists():
            return ""
        with path.open("r", encoding="utf-8") as fh:
            data = yaml.safe_load(fh)
        if not isinstance(data, dict):
            return ""
        prof = (data.get("profiles") or {}).get(profile)
        if not isinstance(prof, dict):
            return ""
        tier_block = prof.get(tier)
        if not isinstance(tier_block, dict):
            return ""
        return str(tier_block.get("vision", "")).strip().lower()
    except Exception:
        log.debug("_profile_tier_vision failed", exc_info=True)
        return ""


def _resolve_cloud_vision_model(
    skills_dir: object | None, provider: str, profile: str, active_model: str
) -> str | None:
    """Resolve a vision-capable cloud model when the active profile's capable
    tier declares vision unavailable (e.g. economy).

    ``profile``: the user's ``cloud_model`` IFF it was a profile name
                 (quality/balanced/economy), else ``""`` (a specific model —
                 we can't assess its tier, so keep current behavior).

    Returns ``"provider/model"`` to route image calls to, or ``None`` when the
    active model already handles vision / profile unknown / no vision default.
    """
    if not profile:
        return None  # specific model config — can't assess; route to active
    vision_level = _profile_tier_vision(skills_dir, profile, "capable")
    if vision_level in _VISION_OK_LEVELS:
        return None  # active model's tier handles vision — no routing needed
    default = _PROVIDER_VISION_DEFAULTS.get(provider)
    if not default:
        return None
    candidate = default if "/" in default else f"{provider}/{default}"
    return candidate if candidate != active_model else None


class _StubProvider(LLMProvider):
    """Placeholder provider when no API key is available.

    Lets the server boot so the user can access the UI to enter the key.
    Every LLM call returns a clear error message instead of crashing.
    """

    async def complete(
        self,
        messages: list[Message],
        system: str | None = None,
        max_tokens: int = 4096,
        temperature: float = 0.7,
        model: str | None = None,
        response_schema: dict | None = None,
    ) -> LLMResponse:
        raise LLMError(_NO_KEY_MSG, provider="none", retryable=False)

    async def stream(
        self,
        messages: list[Message],
        system: str | None = None,
        max_tokens: int = 4096,
        temperature: float = 0.7,
        model: str | None = None,
    ) -> AsyncIterator[StreamChunk]:
        # `model` accepted (ignored) so RoutingProvider can route a cross-
        # provider-no-key stream to this stub without a TypeError. Conforms
        # the stub to the LLMProvider.stream ABC signature.
        yield StreamChunk(delta=_NO_KEY_MSG, done=True)


def _resolve_cloud_api_key(
    settings: Settings, provider: str, credential_store: object | None,
) -> str:
    """The key a live cloud call sends.

    The encrypted store wins when it holds a key for ``provider``. The
    environment (``settings.active_api_key``) is used only when the store
    has none, so a container can boot from ``ANTHROPIC_API_KEY`` and a
    later Settings save is what actually runs. Whitespace is stripped —
    a pasted newline is rejected by providers as an invalid key.
    """
    api_key = ""
    if credential_store is not None:
        try:
            creds = getattr(credential_store, "get", lambda _name: None)(provider)
        except Exception:
            log.debug("credential lookup failed for %s", provider, exc_info=True)
            creds = None
        if isinstance(creds, dict):
            api_key = str(creds.get("api_key") or "").strip()
    if not api_key or api_key == "ollama":
        api_key = str(getattr(settings, "active_api_key", "") or "").strip()
    if api_key == "ollama":
        return ""
    return api_key


def get_provider(
    settings: Settings,
    credential_store: object | None = None,
    credential_pool: object | None = None,
) -> LLMProvider:
    """Create an LLM provider based on current settings.

    Returns a stub provider if no API key is available — the server
    still starts so the user can access the UI to enter the key.

    Model format: "provider/model" for LiteLLM routing.
    Examples:
        anthropic/claude-opus-4-8
        openai/gpt-5.4
        ollama/llama3
        gemini/gemini-2.5-flash

    ``credential_pool``: optional ``CredentialPool`` for rate-limit-aware
    credential rotation in cloud mode. When provided, ``UniversalProvider``
    consults the pool BEFORE each LLM call (acquire) and reports outcomes
    AFTER (success / 429 → cooldown / failure). Falls through to the
    single-credential ``settings.active_api_key`` path on PoolEmpty,
    AllCredentialsCoolingDown, or any pool-side error — the pool is
    additive, never blocking. Local (Ollama) mode ignores the pool.
    """
    fallback = settings.llm.fallback_model or None

    # Resolve Ollama keep_alive ONCE from models.yaml — applies to both
    # pure-local mode AND hybrid cloud-with-routed-local-tiers. The factory
    # reads at provider construction time; ``_hot_swap_llm`` rebuilds the
    # provider on settings change so a YAML edit + tier toggle picks up
    # the new value automatically.
    skills_dir = getattr(settings, "skills_dir", None)
    keep_alive = _load_ollama_keep_alive(skills_dir)
    # Adaptive thinking config (Fable-era P1) — read once, like keep_alive.
    # Applies to BOTH modes: in local mode it's inert (no Ollama model
    # matches the adaptive family gate), but hybrid routing can send
    # cloud-tier calls through this provider, and per-call ``model=``
    # overrides may target adaptive-capable models from either mode.
    thinking_config = _load_thinking_config(skills_dir)
    # Structured outputs kill switch (Fable-era P2) — read once, like
    # thinking. None = enabled (per-call opt-in via response_schema; the
    # provider gates per model family).
    structured_outputs_config = _load_structured_outputs_config(skills_dir)
    # Local context sizing (2026-12-15) — read once, like keep_alive. Applies
    # to both modes: hybrid routing sends cloud-mode calls to Ollama too.
    ollama_context = _load_ollama_context_policy(skills_dir)
    ollama_readiness = _load_ollama_readiness_policy(skills_dir)

    if settings.llm.mode == "local":
        # Resolve the configured model against what's actually installed in
        # Ollama. User config says "llama3" but Ollama has "llama3:latest" —
        # without this fixup every LLM call fails with "Model not found".
        local_name = _resolve_ollama_model(settings.llm.local_model)
        model = f"ollama/{local_name}"
        # Vision routing: when the active chat model is text-only, image
        # calls (receipt extraction, image analysis) route to a vision-capable
        # installed Ollama model so they succeed regardless of the chat model.
        vision_model = _resolve_ollama_vision_model(skills_dir, local_name)
        vision_reason = _vision_unavailable_reason(skills_dir, local_name, vision_model)
        if vision_model and vision_model != model:
            log.info(
                "Vision calls will route to %s (active chat model %s is text-only)",
                vision_model, model,
            )
        elif vision_reason:
            log.info(
                "No vision-capable model installed; vision calls will report a clear "
                "failure (active model %s is text-only)", model,
            )
        return UniversalProvider(
            model=model,
            api_base=OLLAMA_BASE,
            fallback_model=fallback,
            keep_alive=keep_alive,
            vision_model=vision_model,
            vision_unavailable_reason=vision_reason,
            thinking_config=thinking_config,
            structured_outputs_config=structured_outputs_config,
            ollama_context=ollama_context,
            ollama_readiness=ollama_readiness,
        )

    # Cloud mode — build model string
    provider = settings.llm.cloud_provider
    model_name = settings.llm.cloud_model

    # cloud_model may be a quality profile name (quality/balanced/economy) instead of a model name.
    # Resolve to a real model in that case.
    _PROFILE_NAMES = {"quality", "balanced", "economy"}
    # Capture the profile name (if any) BEFORE model_name is reassigned — used
    # below to assess whether the active profile's tier is vision-capable.
    cloud_profile = model_name if model_name in _PROFILE_NAMES else ""
    if model_name in _PROFILE_NAMES:
        # Chat-model default per provider — see PROVIDER_CHAT_DEFAULTS at
        # module level (shared with the /api/llm/cloud/test diagnostic).
        model_name = PROVIDER_CHAT_DEFAULTS.get(provider, "claude-sonnet-5")
        log.info("Resolved quality profile '%s' for %s → %s", settings.llm.cloud_model, provider, model_name)

    model = model_name if "/" in model_name else f"{provider}/{model_name}"

    # Cloud vision routing: when the active profile's capable tier declares
    # vision unavailable (e.g. economy), route image calls to a vision-capable
    # model for the same provider. None for quality/balanced (already
    # vision-capable) and for specific-model configs (can't assess the tier).
    cloud_vision_model = _resolve_cloud_vision_model(skills_dir, provider, cloud_profile, model)
    if cloud_vision_model:
        log.info(
            "Vision calls will route to %s (active cloud profile %r has no vision)",
            cloud_vision_model, cloud_profile,
        )

    # Saved key wins. Settings → LLM writes the encrypted store; the
    # environment is only the bootstrap (copied in once by
    # migrate_env_api_keys). Reading the environment FIRST meant a stale
    # ANTHROPIC_API_KEY / OPENAI_API_KEY kept authenticating every live
    # call — including the scheduler's receipt extraction — after the user
    # had already replaced the key in Settings. The cloud-test route
    # already resolves store-then-env; live calls now do the same.
    api_key = _resolve_cloud_api_key(settings, provider, credential_store)

    if not api_key or api_key == "ollama":
        log.warning(
            "API key not set for %s. Server will start but LLM features are unavailable. "
            "Set the key in Settings > LLM or via ANTHROPIC_API_KEY / OPENAI_API_KEY / "
            "GEMINI_API_KEY / XAI_API_KEY env var.",
            provider,
        )
        return _StubProvider()

    # Pool wiring: pass the pool + provider name through so UniversalProvider's
    # _call_with_retry can rotate credentials per-attempt. Pool-side errors
    # (PoolEmpty when no pool was registered for this provider, or
    # AllCredentialsCoolingDown when every key is in 429 cooldown) fall back
    # to the single-credential ``api_key`` we computed above — the pool is
    # additive, never blocking. ``provider_name`` matches the registration
    # key used by ``auto_register_pools_from_store`` (services named
    # ``pool_<provider>`` register under ``<provider>``).
    return UniversalProvider(
        model=model,
        api_key=api_key,
        fallback_model=fallback,
        credential_pool=credential_pool,
        provider_name=provider,
        keep_alive=keep_alive,
        vision_model=cloud_vision_model,
        thinking_config=thinking_config,
        structured_outputs_config=structured_outputs_config,
        ollama_context=ollama_context,
        ollama_readiness=ollama_readiness,
    )
