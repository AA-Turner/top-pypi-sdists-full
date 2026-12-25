# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Provides vLLM's TKV attention backend."

from __future__ import annotations

from typing import ClassVar

from tkv.engine import Phase, bound_autotune
from tkv.integrations.vllm._adapter import boot_plan
from tkv.integrations.vllm._fold import emit_fold_summary, fold_o_proj_for_pending_instances
from tkv.integrations.vllm._layout_bytes import engine_page_size, slot_bytes
from tkv.integrations.vllm._prefill_prewarm import prewarm_prefill
from tkv.integrations.vllm._profile_attention import install_profile_attention
from tkv.integrations.vllm._profiling_kv import install_profiling_kv_release
from tkv.integrations.vllm._recent_ring import attach_recent_ring, book_memory, predicted_groups
from tkv.integrations.vllm._vllm_compat import (
    AttentionBackend,
    CacheDType,
    get_logger,
)
from tkv.integrations.vllm.attention_impl import TkvAttentionImpl
from tkv.integrations.vllm.bit_allocation import (
    _get_tq_bit_width,
    _get_tq_k_bit_width,
    _get_tq_v_bit_width,
)
from tkv.integrations.vllm.metadata_builder import TkvMetadataBuilder
from tkv.integrations.vllm.specs import (
    TkvFullAttentionSpec,
    TkvSlidingWindowSpec,
    to_tkv_spec,
)

logger = get_logger(__name__)

__all__ = ["TkvAttentionBackend"]

#: Why a hook may have been skipped: the engine resolves its load-time hooks from
#: --attention-backend, before the attention groups exist.
_HOOK_DISPATCH_HINT = (
    "The engine dispatched its load-time hooks without the TURBO_ATTN backend: pass "
    "--attention-backend TURBO_ATTN, or use an engine whose hook dispatch resolves the "
    "backend the tkv cache dtype selects."
)


def _resolve_model_layer_identities(model) -> None:
    "Resolve deferred per-layer indices and bit layouts from each Attention's layer_name."
    modules = getattr(model, "modules", None)
    if not callable(modules):
        return
    for module in modules():
        impl = getattr(module, "impl", None)
        if not isinstance(impl, TkvAttentionImpl) or getattr(impl, "_bypass", None) is not None:
            continue
        layer_name = getattr(module, "layer_name", None)
        if layer_name:
            impl._resolve_layer_identity(layer_name)


class TkvAttentionBackend(AttentionBackend):
    "Provides vLLM's attention backend for the TKV compressed KV cache."

    forward_includes_kv_cache_update: ClassVar[bool] = True
    accept_output_buffer: ClassVar[bool] = True
    supported_kv_cache_dtypes: ClassVar[list[CacheDType]] = ["tkv", "tkv-bypass", "tkv-bf16"]

    @classmethod
    def get_kv_cache_spec_class(cls, spec_kind: str = "full") -> type | None:
        "Return the TKV KV-cache spec class for a spec kind, or None if unsupported."
        if spec_kind == "full":
            return TkvFullAttentionSpec
        if spec_kind == "sliding_window":
            return TkvSlidingWindowSpec
        return None

    @classmethod
    def customize_spec(cls, spec):
        "Convert an engine attention spec to its TKV equivalent."
        return to_tkv_spec(spec)

    @classmethod
    def supported_kv_cache_layouts(cls):
        "Return layouts supported by the packed TKV cache."
        try:
            from vllm.v1.kv_cache_layout import KVCacheLayout
        except ImportError:  # an engine without negotiated KV layouts
            return None
        from tkv.runtime.bypass_bf16 import bypass_mode_active

        compact = (KVCacheLayout.LBNHC, KVCacheLayout.LBHNC)
        if bypass_mode_active():
            return compact
        return (KVCacheLayout.BLNHC, KVCacheLayout.BLHNC, *compact)

    @classmethod
    def on_model_loaded(cls, worker, model) -> None:
        "Initialize model-dependent TKV integrations and preflight checks."
        from tkv.integrations.vllm._lifecycle import (
            advise_prefill_chunk_wave_alignment,
            validate_hybrid_block_size,
            validate_mla_kv_dtype,
        )

        plan = boot_plan()
        plan.adapter.attach(worker.vllm_config, model)
        _resolve_model_layer_identities(model)
        plan.enter(Phase.MODEL_LOADED)
        validate_hybrid_block_size(model, worker.vllm_config)
        validate_mla_kv_dtype(model, worker.vllm_config)
        advise_prefill_chunk_wave_alignment(worker.vllm_config)
        bound_autotune(plan)
        book_memory(plan, kv_groups=predicted_groups(worker))
        # The engine sizes its KV pool from the peak of its profiling pass,
        # which skips attention: have the kernels' own worst launch run in it.
        install_profile_attention(worker, model)
        # The graph-memory estimate that follows binds a throwaway KV cache;
        # the layers must not keep it alive past the engine's teardown.
        install_profiling_kv_release(worker)

        TkvAttentionImpl._tkv_model_ref = model
        logger.info(
            "TKV o_proj-fold: captured model (type=%s)",
            type(model).__name__,
        )
        fold_o_proj_for_pending_instances()
        emit_fold_summary(plan)

    @classmethod
    def on_draft_model_loaded(cls, worker, draft_model) -> None:
        "Store the draft model and resolve pending attention folds."
        plan = boot_plan()
        plan.adapter.attach_draft(draft_model)
        _resolve_model_layer_identities(draft_model)
        logger.info(
            "TKV o_proj-fold: captured draft model (type=%s)",
            type(draft_model).__name__,
        )
        fold_o_proj_for_pending_instances()
        emit_fold_summary(plan)

    @classmethod
    def on_kv_cache_initialized(cls, worker) -> None:
        """Initialize KV-cache integrations and warm decode autotuning."""
        plan = boot_plan()
        # An engine that dispatched this hook but not on_model_loaded skipped the
        # ring, the o_proj fold catch-up and the pre-flight checks.
        plan.require(Phase.MODEL_LOADED, hint=_HOOK_DISPATCH_HINT)
        plan.enter(Phase.KV_READY)
        from tkv.integrations.vllm._offsets import (
            get_layer_offset,
            layer_region,
            publish_offsets_from_config,
            rebind_composite_layers,
            squeeze_packed_head_dim,
        )

        runner = getattr(worker, "model_runner", None)
        squeeze_packed_head_dim(runner)
        publish_offsets_from_config(getattr(runner, "kv_cache_config", None))
        # Bind each composite layer to its own region, then rebuild vLLM's
        # KV-block zeroer from those bindings (it was built in
        # initialize_from_config, before this hook, from the composite
        # tensor, and would zero other layers' pages: turbo-attn#1540).
        if (
            rebind_composite_layers(runner)
            and getattr(runner, "_kv_block_zeroer", None) is not None
        ):
            runner._init_kv_zero_meta()
        # Not best-effort, and ahead of the warm-tune: the warm builds the ring
        # decode variants of the layers this attaches, and a ring that failed
        # to attach must stop the boot rather than serve without it silently.
        attach_recent_ring(worker, getattr(cls, "_tkv_model_ref", None) or runner.model)
        # The prefill side of the same guarantee: the first long prompt must not
        # compile the int8 prefill or race its split builds on the request.
        prewarm_prefill(plan, worker, getattr(cls, "_tkv_model_ref", None) or runner.model)
        # Every layer is initialised (calibrated, folded) by now.
        emit_fold_summary(plan)
        try:
            from tkv.config import tkv_flags

            if not tkv_flags().autotune_splits:
                return
            import torch

            if torch.cuda.is_current_stream_capturing():
                return
            from tkv.integrations.vllm._warm_spec import warm_layer_spec
            from tkv.runtime.autotune import warm_autotune_layers

            model = getattr(cls, "_tkv_model_ref", None)
            if model is None:
                model = worker.model_runner.model
            device = worker.device
            specs: list = []
            for module in model.modules():
                impl = getattr(module, "impl", None)
                if not isinstance(impl, TkvAttentionImpl):
                    continue
                # tkv-bypass impls carry no codec core (no per-layer bits);
                # ``_get_core`` below would resolve declared TKV bits and
                # raise 'TKV_BITS unset'. There is nothing to warm for a
                # raw bf16 slab, so skip them (keeps bypass off the
                # resolve_declared_tkv_bits path entirely).
                if getattr(impl, "_bypass", None) is not None:
                    continue
                kv = getattr(module, "kv_cache", None)
                kv_t = None
                if isinstance(kv, (list, tuple)) and kv:
                    kv_t = kv[0]
                elif torch.is_tensor(kv):
                    kv_t = kv
                if not (torch.is_tensor(kv_t) and kv_t.dim() >= 2 and kv_t.numel() > 0):
                    continue
                # A composite layer serves its own page region; warm on
                # that, so the tuned fingerprint is the one serving looks up.
                off = get_layer_offset(getattr(module, "layer_name", None) or "")
                if off is not None and kv_t.dim() == 3:
                    kv_t = layer_region(kv_t, off[0], off[1])
                # Apply calibration (+ resolve layer identity, KV-sharing
                # owner-ops adoption) BEFORE _get_core, so the Core (and
                # the warm-tune fingerprint captured below via
                # WarmLayerSpec.ops) is built from the SAME calibrated
                # ops real serving will use. See this method's docstring
                # and _ensure_one_time_init's docstring for the full
                # mechanism. model.modules() visits layers in the same
                # (increasing layer_idx) order forward() naturally
                # processes them in, so a KV-sharing owner is always
                # visited — and therefore initialized — before its
                # sharing layer, same invariant forward() already relies on.
                impl._ensure_one_time_init(module)
                core = impl._get_core(device)
                specs.append(warm_layer_spec(core, kv_t))
            if specs:
                warm_autotune_layers(specs, device=device, label="vllm")
        except Exception as e:  # pragma: no cover - best effort
            logger.warning("TKV warm-autotune (vLLM) failed: %s", e)

    @classmethod
    def adjust_kv_budget(cls, profiled_bytes: int, vllm_config) -> int | None:
        "Return a fallback KV-cache budget when needed."
        from tkv.integrations.vllm._lifecycle import apply_kv_budget_fallback

        return apply_kv_budget_fallback(profiled_bytes, vllm_config)

    @classmethod
    def wraps_mla_backend(cls, base_mla_backend_cls):
        "Wrap an MLA backend with TKV support when enabled."
        from tkv.integrations.vllm.mla_impl import (
            make_turboquant_mla_backend_class,
            mla_bypass_active,
            tkv_mla_enabled,
        )

        if not (tkv_mla_enabled() or mla_bypass_active()):
            return None
        wrapper = make_turboquant_mla_backend_class(base_mla_backend_cls)
        logger.info(
            "TKV: wrapping MLA backend %s with TkvMLA",
            getattr(base_mla_backend_cls, "__name__", repr(base_mla_backend_cls)),
        )
        return wrapper

    @classmethod
    def is_ssm(cls) -> bool:
        return False

    @classmethod
    def is_mla(cls) -> bool:
        return False

    @staticmethod
    def get_supported_kernel_block_sizes(kv_cache_spec=None) -> list:
        from vllm.v1.attention.backend import MultipleOf

        return [MultipleOf(16)]

    @staticmethod
    def get_name() -> str:
        # Registered under AttentionBackendEnum.TURBO_ATTN, and the engine
        # resolves this name back through the enum (``AttentionBackendEnum[
        # backend.get_name()]`` in Attention.__init__), so it must be the slot
        # the plugin registered; CUSTOM stays free for third-party plugins.
        return "TURBO_ATTN"

    @staticmethod
    def get_impl_cls() -> type:
        return TkvAttentionImpl

    @staticmethod
    def get_builder_cls() -> type:
        return TkvMetadataBuilder

    @classmethod
    def supports_kv_cache_dtype(cls, kv_cache_dtype: CacheDType | None) -> bool:
        if kv_cache_dtype is None:
            return True
        return kv_cache_dtype in cls.supported_kv_cache_dtypes

    @classmethod
    def validate_configuration(cls, **kwargs) -> list[str]:
        kv_cache_dtype = kwargs.get("kv_cache_dtype")
        if kv_cache_dtype not in cls.supported_kv_cache_dtypes:
            return [f"kv_cache_dtype {kv_cache_dtype} not in {cls.supported_kv_cache_dtypes}"]
        return []

    @staticmethod
    def get_kv_cache_shape(
        num_blocks: int,
        block_size: int,
        num_kv_heads: int,
        head_size: int,
        cache_dtype_str: str = "tq4",
        kv_cache_spec=None,
    ) -> tuple[int, ...]:
        # tkv-bypass: the model's own KV format — the cache's last dim is the
        # engine-declared native slot's width in that slot's element type (no
        # bit-width packing, no composite spec). vLLM does not always thread
        # ``cache_dtype_str`` through this call, so also detect via the
        # spec's dtype, which discriminates only while the native slot is bf16
        # (see ``specs._is_bypass_spec``).
        import torch

        _spec_dtype = getattr(kv_cache_spec, "dtype", None)
        # Bypass detection must be RELIABLE at every call site. The dense-
        # model reshape path (vllm gpu/attn_utils.py::_reshape_kv_cache)
        # passes NO kv_cache_spec and coerces cache_dtype_str to "auto"
        # (our spec's kv_quant_mode is NONE), so the two per-call
        # discriminators below both miss -- the process-global bypass flag
        # (set at impl construction) is the only arch-independent signal.
        # Checked FIRST so bypass NEVER reaches the codec bit-width path
        # (_get_tq_bit_width / resolve_declared_tkv_bits), which would
        # error 'TKV_BITS is unset' and never requires TKV_BITS for bypass.
        from tkv.integrations.vllm.constants import is_bypass_cache_dtype
        from tkv.runtime.bypass_bf16 import bypass_mode_active

        if (
            bypass_mode_active()
            or is_bypass_cache_dtype(cache_dtype_str)
            or _spec_dtype == torch.bfloat16
        ):
            from tkv.runtime.bypass_slot import bypass_kv_slot

            return (
                num_blocks,
                block_size,
                bypass_kv_slot().cache_last_dim(num_kv_heads, head_size),
            )

        # Composite-spec path: when the merged spec carries
        # ``per_layer_offsets``, the slot bytes is the SUM of per-layer
        # slot bytes (the composite layout) rather than a single layer's
        # bit-width product. Each layer's TkvAttentionImpl will slice
        # ``kv_cache[:, :, start:end]`` per the offset lookup at forward
        # time. See TkvFullAttentionSpec._build_composite_spec.
        if (
            kv_cache_spec is not None
            and getattr(kv_cache_spec, "per_layer_offsets", None) is not None
        ):
            offsets = kv_cache_spec.per_layer_offsets
            composite_slot = max(end for (_, end, _, _) in offsets.values())
            return (num_blocks, block_size, composite_slot)

        bw = _get_tq_bit_width()
        # Use per-layer spec bits when available (passed from the
        # gpu_model_runner so each layer gets the right buffer size).
        # Fall back to global env bits for callers that don't pass the spec.
        if kv_cache_spec is not None and hasattr(kv_cache_spec, "tq_k_bit_width"):
            k_bw = kv_cache_spec.tq_k_bit_width
            v_bw = kv_cache_spec.tq_v_bit_width
        else:
            k_bw = _get_tq_k_bit_width()
            v_bw = _get_tq_v_bit_width()
        total_bytes = slot_bytes(
            num_kv_heads,
            head_size,
            k_bw if k_bw is not None else bw,
            v_bw if v_bw is not None else bw,
            page_size=engine_page_size(block_size),
        )
        return (num_blocks, block_size, total_bytes)
