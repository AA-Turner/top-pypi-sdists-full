# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"SGLang integration for TKV."

import inspect
import logging
import sys

import torch

from tkv.engine import (
    BootPlan,
    Phase,
    bound_autotune,
    prepare_calibration,
    prewarm,
    refuse,
)
from tkv.integrations.calibration_bootstrap import (
    maybe_bootstrap_calibration,
    served_model_from_argv,
    serves_tkv_from_argv,
)
from tkv.integrations.sglang._adapter import (
    SglangAdapter,
    owner_layer_ids,
    plan_codec_memory,
    prewarm_layers,
    refuse_unscored_mla_model,
    requested_of_runner,
    ring_layers,
)
from tkv.integrations.sglang._args import runner_args
from tkv.integrations.sglang._recent_ring import warm_stage
from tkv.integrations.sglang._resolution import (  # noqa: F401  (re-exported)
    _FINAL_RESOLUTION_STEP,
    _PRE_RESOLUTION_STEP,
    _SGLANG_BASE,
    _TKV_ATTENTION_BACKEND,
    _TKV_BF16_KV_CACHE_DTYPE,
    _TKV_BYPASS_KV_CACHE_DTYPE,
    _TKV_BYPASS_KV_CACHE_DTYPES,
    _TKV_DECLARATION_SOURCE,
    _TKV_KV_CACHE_DTYPE,
    _TKV_KV_CACHE_DTYPES,
    DEFAULT_CODEC_PAGE_SIZE,
    StaleSglangForkError,
    _declarer,
    _install_resolution_hooks,
    _mamba_track_interval_alignment,
    _model_hf_configs,
    _model_is_mla,
    _model_takes_paged_codec,
    _pair_kv_dtype_and_backend,
    _reject_conflicting_backend,
    _resolve_tkv_server_args,
    _resolving,
    _selects_tkv,
    _tkv_default_page_size,
    _tkv_final_check,
    _tkv_page_size_override,
    _tkv_pre_resolution,
)
from tkv.integrations.sglang._swa import (
    Geometry,
    is_hybrid_swa,
    kv_shape_of,
    layer_range,
    layer_split,
    pools_bytes,
    refuse_unserved_layout,
    swa_geometry,
    window_of,
)
from tkv.runtime.bypass_slot import adopt_bypass_slot

logger = logging.getLogger(__name__)


# The served calibration store (None when TKV_CALIBRATION_FILE is unset).
# Populated once by ``register()`` BEFORE any pool is built so per-layer ops
# can read from it inside :meth:`TkvPool._create_buffers`. Mirrors the vLLM
# backend's ``TkvAttentionImpl._k_calibration`` class attribute.
_CALIBRATION = None  # tkv.runtime.calibration.ServedCalibration | None
_CALIBRATION_LOAD_ATTEMPTED: bool = False


def get_calibration():
    "Return the served calibration store, or None if unavailable."
    return _CALIBRATION


def _load_calibration_once(model: str | None = None) -> None:
    "Load and validate the calibration file once."
    global _CALIBRATION, _CALIBRATION_LOAD_ATTEMPTED
    if _CALIBRATION_LOAD_ATTEMPTED:
        return
    _CALIBRATION_LOAD_ATTEMPTED = True
    from tkv.runtime.calibration import load_calibration_file

    _CALIBRATION = load_calibration_file(model=model)


def _hybrid_config(model_config):
    "Return SGLang's hybrid-architecture config, or None."
    try:
        from sglang.srt.configs.hybrid_arch import mambaish_config
    except ImportError:
        return None
    try:
        return mambaish_config(model_config)
    except Exception:
        return None


def _full_attention_layer_ids(model_config) -> list[int] | None:
    "Return absolute full-attention layer IDs, or None if unknown."
    cfg = _hybrid_config(model_config)
    ids = getattr(cfg, "full_attention_layer_ids", None) if cfg is not None else None
    if ids:
        return [int(i) for i in ids]
    ids = getattr(model_config, "full_attention_layer_ids", None)
    if ids:
        return [int(i) for i in ids]
    for attr in ("hf_text_config", "hf_config"):
        hf = getattr(model_config, attr, None)
        if hf is None:
            continue
        get_text = getattr(hf, "get_text_config", None)
        for candidate in (hf, get_text() if callable(get_text) else None):
            lt = getattr(candidate, "layer_types", None) if candidate is not None else None
            if lt:
                return [i for i, t in enumerate(lt) if t == "full_attention"]
    return None


def _kv_layer_ids(runner) -> list[int]:
    "Return KV-owning layer IDs for the served range."
    return owner_layer_ids(runner, _declared_kv_layer_ids(runner))


def _is_draft_tower(runner) -> bool:
    "Return whether the runner serves a one-block draft head."
    if not bool(getattr(runner, "is_draft_worker", False)):
        return False
    alg = getattr(runner_args(runner), "speculative_algorithm", None)
    return str(getattr(alg, "name", alg)).upper() != "STANDALONE"


def _declared_kv_layer_ids(runner) -> list[int]:
    "Return layer IDs that use the paged KV cache."
    start, end = layer_range(runner)
    # EAGLE/NEXTN DRAFT worker: the draft model is a single-block MTP tower
    # with ONE full-attention layer at layer_id 0. Its ``layer_info`` is the
    # TARGET's range (start_layer=0, end_layer=64, num_effective_layers=64 on
    # Qwen3.6-27B), and its hybrid config is a deepcopy of the TARGET's, so
    # NEITHER the served range NOR ``full_attention_layer_ids`` describes the
    # draft pool. SGLang resolves this by hardcoding ``[0]``
    # (kv_cache_configurator._build_hybrid_linear_kv_pool: "if draft worker,
    # we only need 1 attention layer's kv pool"); match it exactly, or the
    # draft pool is sized for the target's layer count at the target's token
    # budget.
    if bool(getattr(runner, "is_draft_worker", False)):
        # A STANDALONE draft is an ordinary small model with its own layers, not a
        # one-block tower: they all write the draft pool.
        if not _is_draft_tower(runner):
            hf_cfg = getattr(runner.model_config, "hf_config", None)
            num_loops = max(1, int(getattr(hf_cfg, "num_loops", 1) or 1))
            return list(range(int(runner.model_config.num_hidden_layers) * num_loops))
        return [0]
    mc = runner.model_config
    if is_hybrid_swa(runner):
        # Both attention kinds hold KV: the full layers in one pool, the
        # windowed layers in the other.
        return sorted(sum(layer_split(mc, start, end), []))
    full = _full_attention_layer_ids(mc)
    if full:
        ids = sorted(i for i in full if start <= i < end)
        if ids:
            return ids
    # Falling through on a model SGLang itself calls hybrid means we are
    # about to size KV for every layer, including the GDN/linear ones that
    # keep recurrent state elsewhere — a silent multiple of the correct
    # footprint that shows up only as "the codec saved nothing".
    if _hybrid_config(mc) is not None:
        logger.warning(
            "TKV: %s is a hybrid GDN/linear model but its full-attention layer "
            "ids could not be resolved — allocating paged KV for ALL %d served "
            "layers. KV will be oversized by the full-attention fraction and any "
            "codec compression will be cancelled out. Report this: the SGLang "
            "hybrid-config seam has moved again.",
            type(mc).__name__,
            end - start,
        )
    return list(range(start, end))


def _is_mla(runner) -> bool:
    "Return whether SGLang selected MLA attention for the model."
    return bool(getattr(runner, "use_mla_backend", False))


def _build_tkv_mla_pool(runner):
    """Construct :class:`TkvMLAPool` for a shared-KV (MLA) model."""
    bypass = _is_tkv_bypass(runner)
    if not bypass:
        refuse_unscored_mla_model(runner)
    from tkv.integrations.sglang.mla_pool import TkvMLAPool

    mc = runner.model_config
    kv_layer_ids = _kv_layer_ids(runner)
    logger.info(
        "TKV: sizing the %s MLA pool for %d KV layer(s) of %d served "
        "(%d token slots, kv_lora_rank=%d qk_rope_head_dim=%d, %s)",
        "DRAFT" if bool(getattr(runner, "is_draft_worker", False)) else "target",
        len(kv_layer_ids),
        runner.layer_info.num_effective_layers,
        int(runner.max_total_num_tokens),
        int(mc.kv_lora_rank),
        int(mc.qk_rope_head_dim),
        "tkv-bypass" if bypass else "codec",
    )
    return TkvMLAPool(
        size=runner.max_total_num_tokens,
        page_size=runner.page_size,
        # Bypass stores raw activations, so the slab must carry the MODEL's
        # dtype: the plugin registry pins a single storage dtype per
        # kv-cache-dtype name, and a bf16 slab under an fp16 model would be
        # dotted against fp16 queries.
        dtype=(mc.dtype if bypass else runner.kv_cache_dtype),
        kv_lora_rank=int(mc.kv_lora_rank),
        qk_rope_head_dim=int(mc.qk_rope_head_dim),
        layer_num=runner.layer_info.num_effective_layers,
        device=runner.device,
        enable_memory_saver=runner_args(runner).enable_memory_saver,
        start_layer=runner.layer_info.start_layer,
        end_layer=runner.layer_info.end_layer,
        kv_layer_ids=kv_layer_ids,
        tkv_bypass=bypass,
    )


def _require_hybrid_swa_seams(runner) -> None:
    "Require SGLang seams for hybrid sliding-window pool sizing."
    from sglang.srt.plugins import kv_cache as sg_kv

    _require_seam(sg_kv.get_cell_size, "layer_ids", "plugins.kv_cache.get_cell_size")
    if getattr(runner, "swa_max_total_num_tokens", None) is None:
        raise StaleSglangForkError(
            "The installed SGLang is not the TKV fork: its KV-cache configurator does not hand "
            "a hybrid sliding-window model's SWA token count to the pool factory "
            "(runner.swa_max_total_num_tokens). TKV needs arbicity/sglang-turbo `main`; use an "
            "image built from docker/Dockerfile.sglang."
        )


def _build_tkv_pool(runner):
    "Construct the TKV pool from runner configuration."
    from sglang.srt.runtime_context import get_parallel

    from tkv.integrations.sglang.pool import TkvPool
    from tkv.integrations.sglang.swa_pool import build_swa_pool

    if _is_mla(runner):
        return _build_tkv_mla_pool(runner)
    bypass = _is_tkv_bypass(runner)
    kv_layer_ids = _kv_layer_ids(runner)
    attn_tp = get_parallel().attn_tp_size
    num_kv_heads = runner.model_config.get_num_kv_heads(attn_tp)
    num_q_heads = runner.model_config.get_num_attention_heads(attn_tp)
    swa_ids: list[int] = []
    full_rings: list[dict] = []
    full_head_dim = runner.model_config.head_dim
    ring_geometry = Geometry(num_q_heads, num_kv_heads, full_head_dim)
    # The token budget is the full-attention pool's (SGLang sizes a windowed pool from
    # its own count); each pool is its own slot space, so each gets a ring.
    full_ids = ring_ids = kv_layer_ids
    if is_hybrid_swa(runner):
        start, end = layer_range(runner)
        full_ids, swa_ids = (
            owner_layer_ids(runner, ids) for ids in layer_split(runner.model_config, start, end)
        )
        refuse_unserved_layout(runner, full_ids, swa_ids)
        _require_hybrid_swa_seams(runner)
        ring_ids, ring_geometry = swa_ids, swa_geometry(runner, attn_tp)
        full_rings = [ring_layers(runner, full_ids, num_q_heads, num_kv_heads, full_head_dim)]
    cell_size = _tkv_cell_size(runner, len(full_ids), full_ids if swa_ids else None)
    plan = BootPlan(
        SglangAdapter(
            runner,
            kv_layer_ids=kv_layer_ids,
            num_q_heads=num_q_heads,
            num_kv_heads=num_kv_heads,
            cell_size=cell_size,
        ),
        engine="SGLang",
        begins=Phase.MODEL_LOADED,
    )
    plan.enter(Phase.MODEL_LOADED)
    refuse(plan, requested_of_runner(runner), check_layers=True)

    # Mirror SGLang's built-in pools: enable the KV-copy path whenever a
    # speculative algorithm is configured (the spec worker calls
    # pool.move_kv_cache to duplicate verified draft KV). Our pool
    # overrides move_kv_cache with a per-layer whole-slot copy.
    spec_on = getattr(runner_args(runner), "speculative_algorithm", None) is not None
    # TARGET runner + spec decode → pre-compile the MTP verify fused kernel
    # at the serving tile width during the pool's warm-tune (mirrors the
    # backend's _mtp_verify_enabled gate, chain or tree; the draft runner
    # never verifies, so skip there).
    _draft_tokens = int(getattr(runner_args(runner), "speculative_num_draft_tokens", 0) or 0)
    mtp_block_ms = (
        [_draft_tokens]
        if (spec_on and _draft_tokens > 1 and not bool(getattr(runner, "is_draft_worker", False)))
        else None
    )
    bound_autotune(plan)
    # The bypass slab has no ring, but its split-KV partials are still reserved.
    ring_plan, full_ring_plan = (
        *plan_codec_memory(
            plan,
            runner,
            ring_ids,
            num_q_heads=ring_geometry.num_q_heads,
            num_kv_heads=ring_geometry.num_kv_heads,
            head_dim=ring_geometry.head_dim,
            cell_size=cell_size,
            kv_budget_bytes=pools_bytes(
                runner, cell_size, _tkv_cell_size(runner, len(swa_ids), swa_ids)
            )
            if swa_ids
            else None,
            extra_ring_layers=full_rings,
            bf16_slab=bypass,
        ).rings,
        None,
    )[:2]
    plan.enter(Phase.KV_BOOKED)
    logger.info(
        "TKV: sizing the %s pool for %d KV layer(s) of %d served (%d token slots); "
        "GDN/linear layers use the mamba pool.",
        "DRAFT" if bool(getattr(runner, "is_draft_worker", False)) else "target",
        len(kv_layer_ids),
        runner.layer_info.num_effective_layers,
        int(runner.max_total_num_tokens),
    )
    args = runner_args(runner)
    pool_args = dict(
        page_major=(
            not getattr(args, "enable_hierarchical_cache", False)
            and (getattr(args, "disaggregation_mode", "null") or "null") == "null"
        ),
        page_size=runner.page_size,
        dtype=runner.kv_cache_dtype,  # ignored by us; pool stores uint8 (codec) or bf16 (bypass)
        tkv_bypass=bypass,
        layer_num=runner.layer_info.num_effective_layers,
        device=runner.device,
        enable_memory_saver=runner_args(runner).enable_memory_saver,
        start_layer=runner.layer_info.start_layer,
        end_layer=runner.layer_info.end_layer,
        enable_alt_stream=not runner_args(runner).enable_pdmux,
        enable_kv_cache_copy=spec_on,
        mtp_block_ms=mtp_block_ms,
        draft_head=_is_draft_tower(runner),
    )
    full_geometry = dict(head_num=num_kv_heads, num_q_heads=num_q_heads, head_dim=full_head_dim)
    if swa_ids:
        pool = build_swa_pool(
            runner,
            full_ids=full_ids,
            swa_ids=swa_ids,
            ring_plan=ring_plan,
            full_ring_plan=full_ring_plan,
            full_geometry=full_geometry,
            swa_geometry=ring_geometry,
            window=window_of(runner),
            pool_args=pool_args,
        )
    else:
        pool = TkvPool(
            size=runner.max_total_num_tokens,
            kv_layer_ids=kv_layer_ids,
            recent_ring=ring_plan,
            **full_geometry,
            **pool_args,
        )
    pool.boot_plan = plan
    warm_stage(pool, runner)
    _prewarm_prefill(plan, pool, runner)
    return pool


def _prewarm_prefill(plan, pool, runner) -> None:
    "Prewarm prefill kernels and split-selection logic for the pool."
    if getattr(pool, "_tkv_bypass", False) or bool(getattr(runner, "is_draft_worker", False)):
        return
    sa = runner_args(runner)
    prewarm(
        plan,
        lambda: prewarm_layers(pool, runner),
        device=runner.device,
        dtype=runner.model_config.dtype,
        mtp_block_m=max(pool._mtp_block_ms) if pool._mtp_block_ms else None,
        # The scheduler batches up to max_prefill_tokens, wider than the chunk
        # the scratch is reserved for.
        max_num_batched_tokens=max(
            int(getattr(sa, "chunked_prefill_size", 0) or 0),
            int(getattr(sa, "max_prefill_tokens", 0) or 0),
            1,
        ),
    )


def _tkv_cell_size(runner, num_layers: int, layer_ids: list[int] | None = None) -> int:
    "Return the per-token KV cost in bytes for the pool."
    from sglang.srt.runtime_context import get_parallel

    from tkv.runtime.calibration import resolve_per_layer_tkv_bits
    from tkv.runtime.layout import slot_bytes

    if _is_mla(runner):
        return _tkv_mla_cell_size(runner)

    # Size by the layers that actually hold KV (full-attention only on a
    # hybrid model) — must match what TkvPool allocates, else the token
    # budget and the allocation drift. ``num_layers`` (the configurator's
    # count) is ignored in favour of the real KV-layer set.
    ids = (
        _kv_layer_ids(runner)
        if layer_ids is None
        else owner_layer_ids(runner, [int(i) for i in layer_ids])
    )
    # Per layer: a windowed layer's heads can differ from a full layer's.
    shapes = [kv_shape_of(runner, i, get_parallel().attn_tp_size) for i in ids]
    if _is_tkv_bypass(runner):
        # tkv-bypass: the engine-declared native slot, one per layer. No
        # bit-width packing; must equal what TkvPool's bypass branch
        # allocates (lockstep).
        from tkv.runtime.bypass_slot import bypass_kv_slot

        return sum(bypass_kv_slot().slot_bytes(heads, dim) for heads, dim in shapes)
    per_layer = resolve_per_layer_tkv_bits(len(ids), layer_ids=ids)
    return sum(
        slot_bytes(
            num_kv_heads=heads,
            head_dim=dim,
            k_bits=k_bits,
            v_bits=v_bits,
            page_size=int(runner.page_size),
        )
        for (heads, dim), (k_bits, v_bits) in zip(shapes, per_layer, strict=True)
    )


def _tkv_mla_cell_size(runner) -> int:
    "Return the per-token shared-KV cost for MLA layers."
    from tkv.runtime.mla import mla_slot_bytes

    mc = runner.model_config
    lora, rope = int(mc.kv_lora_rank), int(mc.qk_rope_head_dim)
    n = len(_kv_layer_ids(runner))
    if _is_tkv_bypass(runner):
        # The engine-declared native slot, one shared latent per token.
        from tkv.runtime.bypass_slot import bypass_latent_slot

        return n * bypass_latent_slot().slot_bytes(1, lora + rope)
    from tkv.runtime.calibration import resolve_declared_tkv_bits

    return n * mla_slot_bytes(
        kv_lora_rank=lora,
        qk_rope_head_dim=rope,
        k_bit_width=int(resolve_declared_tkv_bits()[0]),
    )


def _create_tkv_backend(runner):
    if _is_mla(runner):
        from tkv.integrations.sglang.mla_backend import TkvMLAAttnBackend

        return TkvMLAAttnBackend(runner)
    from tkv.integrations.sglang.backend import TkvAttnBackend

    return TkvAttnBackend(runner)


def _create_tkv_multi_step_backend(runner, topk: int, speculative_num_steps: int):
    "Create the multi-step draft decode backend."
    if _is_mla(runner):
        raise NotImplementedError(
            "TKV MLA (shared-KV) serving has no speculative-decode draft "
            "backend: the per-step draft decode would need the MLA fused "
            "kernel driven off draft metadata, which is not wired. Serve "
            "DeepSeek-family models with --kv-cache-dtype tkv without "
            "--speculative-algorithm."
        )
    from tkv.integrations.sglang._multistep import TkvMultiStepDraftBackend

    return TkvMultiStepDraftBackend(runner, topk, speculative_num_steps)


def _is_tkv_bypass(runner) -> bool:
    "Return whether the run selected tkv-bypass / tkv-bf16 mode."
    sa = runner_args(runner)
    return getattr(sa, "kv_cache_dtype", None) in _TKV_BYPASS_KV_CACHE_DTYPES


def _require_seam(fn, param: str, where: str) -> None:
    "Require that a function accepts the specified parameter."
    params = inspect.signature(fn).parameters
    if param in params or any(p.kind is p.VAR_KEYWORD for p in params.values()):
        return
    raise StaleSglangForkError(
        f"The installed SGLang is not the TKV fork: {where}() has no {param!r} "
        f"parameter. TKV needs arbicity/sglang-turbo `main` (upstream {_SGLANG_BASE} plus "
        "the plugin-seam commit: sglang/srt/plugins/{attention,kv_cache}.py with "
        "cell_size_factory and multi_step_factory). Use an image built from "
        "docker/Dockerfile.sglang "
        f"or overlay that fork onto a {_SGLANG_BASE} install."
    )


_CONFIG_PLAN = None


def _register_kv_dtype(name: str, torch_dtype) -> None:
    "Register a cache dtype with the TKV pool factory."
    from sglang.srt.plugins import kv_cache as sg_kv

    sg_kv.register(
        name,
        torch_dtype=torch_dtype,
        pool_factory=_build_tkv_pool,
        paired_attention_backend=_TKV_ATTENTION_BACKEND,
        cell_size_factory=_tkv_cell_size,
    )


def _config_plan():
    "Return this process's configuration-phase boot plan."
    global _CONFIG_PLAN
    if _CONFIG_PLAN is None:
        _CONFIG_PLAN = BootPlan(SglangAdapter(binder=_register_kv_dtype), engine="SGLang")
        _CONFIG_PLAN.enter(Phase.CONFIG)
    return _CONFIG_PLAN


def _adopt_bypass_kv_cache_dtype(slot) -> None:
    "Bind tkv-bypass and tkv-bf16 to the dtype required by the native slot."
    adapter = _config_plan().adapter
    for dtype_name in _TKV_BYPASS_KV_CACHE_DTYPES:
        adapter.bind_cache_dtype(dtype_name, slot.cache_dtype)


def register() -> None:
    "Register TKV's cache dtype, attention backend, and resolution hooks with SGLang."
    try:
        from sglang.srt.plugins import attention as sg_attn
        from sglang.srt.plugins import kv_cache as sg_kv
        from sglang.srt.server_args import (
            add_attention_backend_choices,
            add_kv_cache_dtype_choices,
        )
    except ImportError as e:
        raise StaleSglangForkError(
            f"The installed SGLang is not the TKV fork ({e}). TKV needs "
            f"arbicity/sglang-turbo `main` (upstream {_SGLANG_BASE} plus the plugin-seam commit: "
            "sglang/srt/plugins/{attention,kv_cache}.py and the extensible "
            "kv-cache-dtype / attention-backend choices in server_args). Use an image "
            "built from docker/Dockerfile.sglang."
        ) from e

    # Preflight + calibration load run BEFORE we touch SGLang's plugin
    # registries so a malformed bundle aborts boot before any model
    # weights are pulled. Mirrors the vLLM plugin's order: preflight →
    # calibration → backend registration.
    plan = _config_plan()
    # An engine that also serves other cache dtypes through this plugin calibrates
    # only the deployment that serves tkv.
    prepare_calibration(
        plan,
        bootstrap=maybe_bootstrap_calibration,
        enforce=serves_tkv_from_argv(sys.argv),
        model=served_model_from_argv(sys.argv),
    )
    _load_calibration_once(served_model_from_argv(sys.argv))
    _require_seam(sg_kv.register, "cell_size_factory", "plugins.kv_cache.register")

    add_kv_cache_dtype_choices(list(_TKV_KV_CACHE_DTYPES))
    add_attention_backend_choices([_TKV_ATTENTION_BACKEND])
    # ``tkv`` first: ``find_dtype_paired_with_backend`` returns the FIRST
    # dtype paired with ``turbo-attn``, and a bare ``--attention-backend
    # turbo-attn`` must resolve to the codec, not to the bypass arm.
    plan.adapter.bind_cache_dtype(_TKV_KV_CACHE_DTYPE, torch.uint8)
    _require_seam(sg_attn.register, "multi_step_factory", "plugins.attention.register")
    _require_seam(sg_attn.register, "paged_tree_speculation", "plugins.attention.register")
    # paged_tree_speculation: the draft-tree decode reads each branch's
    # page-aligned pages with the duplicated prefix tail
    # (_metadata.draft_branch_block_table), the layout SGLang's
    # topk > 1 / page_size > 1 gate asks a backend for.
    sg_attn.register(
        _TKV_ATTENTION_BACKEND,
        _create_tkv_backend,
        multi_step_factory=_create_tkv_multi_step_backend,
        paged_tree_speculation=True,
    )
    adopt_bypass_slot(_adopt_bypass_kv_cache_dtype)
    _install_resolution_hooks()
    logger.info(
        "TKV: registered kv-cache-dtype=%s and attention-backend='%s' "
        "via sglang.srt.plugins; either flag alone implies the other",
        list(_TKV_KV_CACHE_DTYPES),
        _TKV_ATTENTION_BACKEND,
    )
