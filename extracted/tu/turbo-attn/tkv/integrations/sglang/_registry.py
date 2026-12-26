# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"In-process KV-cache / attention registry and upstream SGLang HookRegistry wiring."

from __future__ import annotations

import importlib.metadata
import logging
import weakref
from collections.abc import Callable, Collection
from dataclasses import dataclass
from typing import Any

import torch

logger = logging.getLogger("tkv.integrations.sglang")


# ── KV-cache registry ──────────────────────────────────────────────────


@dataclass(frozen=True)
class _KVCacheEntry:
    torch_dtype: torch.dtype
    pool_factory: Callable[[Any], Any]
    paired_attention_backend: str | None
    cell_size_factory: Callable[..., int] | None = None


_KV_REGISTRY: dict[str, _KVCacheEntry] = {}


def register_kv_cache(
    name: str,
    *,
    torch_dtype: torch.dtype,
    pool_factory: Callable[[Any], Any],
    paired_attention_backend: str | None = None,
    cell_size_factory: Callable[..., int] | None = None,
) -> None:
    "Register a TKV KV-cache dtype, its storage dtype, pool factory, and cell-size factory."
    _KV_REGISTRY[name] = _KVCacheEntry(
        torch_dtype=torch_dtype,
        pool_factory=pool_factory,
        paired_attention_backend=paired_attention_backend,
        cell_size_factory=cell_size_factory,
    )


def is_kv_cache_registered(name: str | None) -> bool:
    "Return whether ``name`` is a registered TKV KV-cache dtype."
    return name is not None and name in _KV_REGISTRY


def registered_kv_cache_names() -> list[str]:
    "Return registered TKV KV-cache dtype names."
    return list(_KV_REGISTRY.keys())


def get_kv_cache_torch_dtype(name: str) -> torch.dtype:
    "Return the torch storage dtype registered for ``name``."
    return _KV_REGISTRY[name].torch_dtype


def build_kv_cache_pool(name: str, runner: Any) -> Any:
    "Construct the KV pool for ``name`` using its registered factory."
    return _KV_REGISTRY[name].pool_factory(runner)


def get_paired_attention_backend(name: str) -> str | None:
    "Return the attention backend paired with KV-cache dtype ``name``, or ``None``."
    entry = _KV_REGISTRY.get(name)
    return entry.paired_attention_backend if entry is not None else None


def find_dtype_paired_with_backend(backend_name: str) -> str | None:
    "Return the first KV-cache dtype paired with ``backend_name``, or ``None``."
    for dtype_name, entry in _KV_REGISTRY.items():
        if entry.paired_attention_backend == backend_name:
            return dtype_name
    return None


def has_kv_cache_cell_size(name: str) -> bool:
    "Return whether ``name`` registered a ``cell_size_factory``."
    entry = _KV_REGISTRY.get(name)
    return entry is not None and entry.cell_size_factory is not None


def get_kv_cache_cell_size(
    name: str,
    runner: Any,
    num_layers: int,
    layer_ids: list[int] | None = None,
) -> int:
    "Return per-token KV cost in bytes across ``num_layers`` (or ``layer_ids``)."
    factory = _KV_REGISTRY[name].cell_size_factory
    if factory is None:
        raise TypeError(f"KV-cache plugin {name!r} registered no cell_size_factory")
    if layer_ids is None:
        return int(factory(runner, num_layers))
    return int(factory(runner, num_layers, layer_ids=list(layer_ids)))


# ── Attention-backend registry ─────────────────────────────────────────


_PLUGIN_ATTENTION_BACKENDS: set[str] = set()
_MULTI_STEP_ATTENTION_BACKENDS: dict[str, Callable[[Any, int, int], Any]] = {}
_PAGED_TREE_SPEC_PLUGIN_BACKENDS: set[str] = set()


def register_attention_backend(
    name: str,
    factory: Callable[[Any], Any],
    multi_step_factory: Callable[[Any, int, int], Any] | None = None,
    *,
    paged_tree_speculation: bool = False,
) -> None:
    "Register an attention backend with upstream SGLang's ATTENTION_BACKENDS."
    from sglang.srt.layers.attention import attention_registry as sg_attn_reg

    sg_attn_reg.ATTENTION_BACKENDS[name] = factory
    sm100 = getattr(sg_attn_reg, "HYBRID_GDN_SM100_BACKENDS", None)
    if isinstance(sm100, set):
        sm100.add(name)

    # Optional module-level allowlist for GptOssForCausalLM (present in sglang-turbo).
    try:
        from sglang.srt.arg_groups import model_hook as sg_model_hook
    except ImportError:
        sg_model_hook = None
    gpt_oss = getattr(sg_model_hook, "GPT_OSS_SUPPORTED_ATTENTION_BACKENDS", None)
    if isinstance(gpt_oss, list) and name not in gpt_oss:
        gpt_oss.append(name)

    _PLUGIN_ATTENTION_BACKENDS.add(name)
    if multi_step_factory is not None:
        _MULTI_STEP_ATTENTION_BACKENDS[name] = multi_step_factory
    if paged_tree_speculation:
        _PAGED_TREE_SPEC_PLUGIN_BACKENDS.add(name)
    else:
        _PAGED_TREE_SPEC_PLUGIN_BACKENDS.discard(name)


def is_plugin_attention_backend(name: str | None) -> bool:
    "Return whether ``name`` was registered via :func:`register_attention_backend`."
    return name is not None and name in _PLUGIN_ATTENTION_BACKENDS


def plugin_attention_backends() -> frozenset[str]:
    "Return the set of registered plugin attention backend names."
    return frozenset(_PLUGIN_ATTENTION_BACKENDS)


def get_multi_step_factory(name: str | None) -> Callable[[Any, int, int], Any] | None:
    "Return the registered multi-step draft-decode factory for ``name``."
    if name is None:
        return None
    return _MULTI_STEP_ATTENTION_BACKENDS.get(name)


def supports_paged_tree_speculation(name: str | None) -> bool:
    "Return whether ``name`` declared paged-tree speculation support."
    return name is not None and name in _PAGED_TREE_SPEC_PLUGIN_BACKENDS


# ── KVCacheConfigurator -> ModelRunner side-table ──────────────────────
# KVCacheConfigurator is a slots=True dataclass in upstream SGLang v1.0.0, so
# we cannot attach a `model_runner` attribute directly to it. Track the owning
# ModelRunner via a side-table keyed by id(kvc) with weakrefs to the runner.


_KVC_TO_RUNNER: dict[int, weakref.ReferenceType[Any]] = {}


def _bind_kvc_runner(kvc: Any, runner: Any) -> None:
    if kvc is None or runner is None:
        return
    try:
        _KVC_TO_RUNNER[id(kvc)] = weakref.ref(runner)
    except TypeError:
        # Fallback for test doubles that do not support weakrefs.
        _KVC_TO_RUNNER[id(kvc)] = lambda r=runner: r  # type: ignore[assignment]


def _runner_for_kvc(kvc: Any) -> Any:
    direct = getattr(kvc, "model_runner", None)
    if direct is not None:
        return direct
    ref = _KVC_TO_RUNNER.get(id(kvc))
    runner = ref() if ref is not None else None
    if runner is None:
        raise RuntimeError(
            "TKV: KVCacheConfigurator has no associated ModelRunner; "
            "ensure tkv.integrations.sglang.register() ran before ModelRunner init."
        )
    return runner


# ── Upstream HookRegistry callbacks ────────────────────────────────────


def _hook_init_kv_cache_configurator(result: Any, self: Any, *args: Any, **kwargs: Any) -> Any:
    _bind_kvc_runner(getattr(self, "kv_cache_configurator", None), self)
    return result


def _hook_configure_kv_cache_dtype(original_fn: Callable[..., Any], self: Any) -> Any:
    from sglang.srt.runtime_context import get_model
    from sglang.srt.utils import log_info_on_rank0

    plugin_dtype = get_model().kv_cache_dtype
    if is_kv_cache_registered(plugin_dtype):
        if self.is_draft_worker:
            self.kv_cache_dtype = getattr(self, "dtype", torch.bfloat16)
            self.kv_cache_dtype_str = "auto"
            log_info_on_rank0(
                logger,
                f"Draft worker: plugin KV dtype "
                f"{plugin_dtype!r} not inheritable; "
                f"using model compute dtype {self.kv_cache_dtype}.",
            )
        else:
            self.kv_cache_dtype = get_kv_cache_torch_dtype(plugin_dtype)
            self.kv_cache_dtype_str = plugin_dtype
            log_info_on_rank0(
                logger,
                f"Using plugin KV cache dtype: {plugin_dtype} (storage={self.kv_cache_dtype})",
            )
        return None
    return original_fn(self)


def _hook_build_token_to_kv_pool(
    original_fn: Callable[..., Any],
    self: Any,
    *,
    sizes: Any,
    is_dsa_model: bool,
    is_compressed_kv_model: bool,
    req_to_token_pool: Any,
    state: Any = None,
) -> Any:
    from sglang.srt.runtime_context import get_model

    plugin_dtype = get_model().kv_cache_dtype
    if is_kv_cache_registered(plugin_dtype):
        mtp_pool = self._build_mtp_kv_shard_pool(
            sizes=sizes,
            is_dsa_model=is_dsa_model,
            is_compressed_kv_model=is_compressed_kv_model,
        )
        if mtp_pool is not None:
            return mtp_pool
        runner = _runner_for_kvc(self)
        runner.max_total_num_tokens = sizes.max_total_num_tokens
        if self.is_hybrid_swa:
            runner.full_max_total_num_tokens = sizes.full_max_total_num_tokens
            runner.swa_max_total_num_tokens = sizes.swa_max_total_num_tokens
        return build_kv_cache_pool(plugin_dtype, runner)
    return original_fn(
        self,
        sizes=sizes,
        is_dsa_model=is_dsa_model,
        is_compressed_kv_model=is_compressed_kv_model,
        req_to_token_pool=req_to_token_pool,
        state=state,
    )


def _hook_compute_cell_size(
    original_fn: Callable[..., Any],
    self: Any,
    kvc: Any,
    num_layers: int,
    dcp_size: int | None = None,
) -> int:
    from sglang.srt.runtime_context import get_model

    plugin_name = get_model().kv_cache_dtype
    if is_kv_cache_registered(plugin_name) and has_kv_cache_cell_size(plugin_name):
        return get_kv_cache_cell_size(plugin_name, _runner_for_kvc(kvc), num_layers)
    return original_fn(self, kvc, num_layers, dcp_size=dcp_size)


def _hook_hybrid_swa_pool_init(result: Any, self: Any, kvc: Any, *args: Any, **kwargs: Any) -> Any:
    from sglang.srt.runtime_context import get_model

    plugin_name = get_model().kv_cache_dtype
    if is_kv_cache_registered(plugin_name) and has_kv_cache_cell_size(plugin_name):
        full_ids = list(kvc.layer_info.full_attention_layer_ids or [])
        swa_ids = list(kvc.layer_info.swa_attention_layer_ids)
        runner = _runner_for_kvc(kvc)
        full_bytes = (
            get_kv_cache_cell_size(plugin_name, runner, len(full_ids), layer_ids=full_ids)
            if full_ids
            else 0
        )
        swa_bytes = get_kv_cache_cell_size(plugin_name, runner, len(swa_ids), layer_ids=swa_ids)
        self._full_per_token = full_bytes / max(self._full_layers_num, 1)
        self._swa_per_token = swa_bytes / self._swa_layers_num
        self._recompute_cell_size()
    return result


def _hook_create_decode_backend(original_fn: Callable[..., Any], self: Any) -> Any:
    if self.speculative_num_steps <= 1:
        return None
    if self.qsa_profile is not None:
        return original_fn(self)
    from sglang.srt.runtime_context import attention_backends

    _, decode_backend = attention_backends()
    backend_type = self.draft_attn_backend or decode_backend
    multi_step_factory = get_multi_step_factory(backend_type)
    if multi_step_factory is not None:
        from sglang.srt.speculative.draft_utils import _assert_draft_needs_no_conv_sidecar

        _assert_draft_needs_no_conv_sidecar(self.draft_model_runner)
        return multi_step_factory(self.draft_model_runner, self.topk, self.speculative_num_steps)
    return original_fn(self)


def _hook_create_draft_extend_backend(original_fn: Callable[..., Any], self: Any) -> Any:
    if self.qsa_profile is not None:
        return original_fn(self)
    from sglang.srt.runtime_context import attention_backends, get_spec

    backend_name = (
        "decode_attention_backend"
        if get_spec().speculative_attention_mode == "decode"
        else "prefill_attention_backend"
    )
    prefill_backend, decode_backend = attention_backends()
    backend_type = self.draft_attn_backend or (
        decode_backend if backend_name == "decode_attention_backend" else prefill_backend
    )
    if is_plugin_attention_backend(backend_type):
        from sglang.srt.layers.attention.attention_registry import (
            ATTENTION_BACKENDS,
            attn_backend_wrapper_for_draft_extend,
        )

        backend = ATTENTION_BACKENDS[backend_type](self.draft_model_runner)
        wrapped = attn_backend_wrapper_for_draft_extend(self.draft_model_runner, backend)
        if wrapped is not backend and wrapped is not None and backend is not None:
            wrapped.prefill_attention_backend_str = backend.prefill_attention_backend_str
            wrapped.decode_attention_backend_str = backend.decode_attention_backend_str
        return wrapped
    return original_fn(self)


def _hook_attn_backend_wrapper(
    original_fn: Callable[..., Any], runner: Any, full_attn_backend: Any
) -> Any:
    # Upstream's SM120 Blackwell hybrid-GDN guard checks a local literal set
    # {"triton", "trtllm_mha", "flashinfer"} against runner.{prefill,decode}_attention_backend_str.
    # Neither GDNAttnBackend nor HybridLinearAttnBackend reads those strings, so
    # temporarily substitute "triton" for registered plugin names and restore in finally.
    orig_prefill = getattr(runner, "prefill_attention_backend_str", None)
    orig_decode = getattr(runner, "decode_attention_backend_str", None)
    swap_prefill = is_plugin_attention_backend(orig_prefill)
    swap_decode = is_plugin_attention_backend(orig_decode)
    if not (swap_prefill or swap_decode):
        return original_fn(runner, full_attn_backend)
    if swap_prefill:
        runner.prefill_attention_backend_str = "triton"
    if swap_decode:
        runner.decode_attention_backend_str = "triton"
    try:
        return original_fn(runner, full_attn_backend)
    finally:
        if swap_prefill:
            runner.prefill_attention_backend_str = orig_prefill
        if swap_decode:
            runner.decode_attention_backend_str = orig_decode


def _hook_handle_eagle_family(original_fn: Callable[..., Any], server_args: Any) -> Any:
    try:
        return original_fn(server_args)
    except ValueError as exc:
        if "speculative_eagle_topk > 1 with page_size > 1" in str(exc):
            from sglang.srt.arg_groups.overrides import resolved_view

            if supports_paged_tree_speculation(resolved_view(server_args).attention_backend):
                return None
        raise


def _hook_gemma4_attention_backends(
    result: tuple[str, ...], *args: Any, **kwargs: Any
) -> tuple[str, ...]:
    extra = tuple(sorted(_PLUGIN_ATTENTION_BACKENDS))
    if not extra:
        return result
    return tuple(result) + tuple(b for b in extra if b not in result)


def _hook_handle_model_specific_adjustments(
    original_fn: Callable[..., Any], server_args: Any
) -> Any:
    """Allow registered plugin attention backends on GptOssForCausalLM without a fork patch."""
    if not _PLUGIN_ATTENTION_BACKENDS:
        return original_fn(server_args)
    from sglang.srt.arg_groups import model_hook as sg_model_hook

    orig_attn_backends_of = sg_model_hook.attention_backends_of

    def _mapped_attention_backends_of(cfg: Any) -> tuple[Any, Any]:
        prefill_b, decode_b = orig_attn_backends_of(cfg)
        return (
            "triton" if is_plugin_attention_backend(prefill_b) else prefill_b,
            "triton" if is_plugin_attention_backend(decode_b) else decode_b,
        )

    sg_model_hook.attention_backends_of = _mapped_attention_backends_of
    try:
        return original_fn(server_args)
    finally:
        sg_model_hook.attention_backends_of = orig_attn_backends_of


def _hook_qwen3_5_init(
    original_fn: Callable[..., Any], self: Any, *args: Any, **kwargs: Any
) -> Any:
    """Build Qwen3.5 NEXTN draft embed_tokens on meta under PP=1 to avoid transient OOM."""
    is_nextn = bool(kwargs.get("is_nextn", args[3] if len(args) > 3 else False))
    if not is_nextn:
        return original_fn(self, *args, **kwargs)
    from sglang.srt.runtime_context import get_parallel

    use_meta = get_parallel().pp_group.world_size == 1
    if not use_meta:
        return original_fn(self, *args, **kwargs)
    self._tkv_meta_embed_tokens = True
    try:
        return original_fn(self, *args, **kwargs)
    finally:
        if hasattr(self, "_tkv_meta_embed_tokens"):
            delattr(self, "_tkv_meta_embed_tokens")


def _hook_qwen3_5_build_embed_tokens(
    original_fn: Callable[..., Any], self: Any, *args: Any, **kwargs: Any
) -> Any:
    if getattr(self, "_tkv_meta_embed_tokens", False):
        with torch.device("meta"):
            return original_fn(self, *args, **kwargs)
    return original_fn(self, *args, **kwargs)


def _hook_qwen3_5_mtp_init(
    original_fn: Callable[..., Any], self: Any, *args: Any, **kwargs: Any
) -> Any:
    """Build Qwen3.5 MTP lm_head on meta; set_embed_and_head() rebinds it to the target."""
    from sglang.srt.models import qwen3_5_mtp as sg_qwen3_5_mtp

    orig_lm_head = sg_qwen3_5_mtp.ParallelLMHead

    def _meta_lm_head(*head_args: Any, **head_kwargs: Any) -> Any:
        with torch.device("meta"):
            return orig_lm_head(*head_args, **head_kwargs)

    sg_qwen3_5_mtp.ParallelLMHead = _meta_lm_head
    try:
        return original_fn(self, *args, **kwargs)
    finally:
        sg_qwen3_5_mtp.ParallelLMHead = orig_lm_head


_HOOKS_INSTALLED = False

from tkv.integrations.sglang._gdn_replayssm_native import (  # noqa: E402
    GDN_REPLAYSSM_HOOK_SPECS,
)

_HOOK_SPECS: tuple[tuple[str, Callable[..., Any], str], ...] = (
    (
        "sglang.srt.model_executor.model_runner.ModelRunner.init_kv_cache_configurator",
        _hook_init_kv_cache_configurator,
        "AFTER",
    ),
    (
        "sglang.srt.model_executor.model_runner.ModelRunner.configure_kv_cache_dtype",
        _hook_configure_kv_cache_dtype,
        "AROUND",
    ),
    (
        "sglang.srt.mem_cache.kv_cache_configurator.KVCacheConfigurator._build_token_to_kv_pool",
        _hook_build_token_to_kv_pool,
        "AROUND",
    ),
    (
        "sglang.srt.model_executor.pool_configurator.DefaultPoolConfigurator._compute_cell_size",
        _hook_compute_cell_size,
        "AROUND",
    ),
    (
        "sglang.srt.model_executor.pool_configurator.HybridSWAPoolConfigurator.__init__",
        _hook_hybrid_swa_pool_init,
        "AFTER",
    ),
    (
        "sglang.srt.speculative.draft_utils.DraftBackendFactory.create_decode_backend",
        _hook_create_decode_backend,
        "AROUND",
    ),
    (
        "sglang.srt.speculative.draft_utils.DraftBackendFactory.create_draft_extend_backend",
        _hook_create_draft_extend_backend,
        "AROUND",
    ),
    (
        "sglang.srt.layers.attention.attention_registry.attn_backend_wrapper",
        _hook_attn_backend_wrapper,
        "AROUND",
    ),
    (
        "sglang.srt.arg_groups.speculative_hook._handle_eagle_family",
        _hook_handle_eagle_family,
        "AROUND",
    ),
    (
        "sglang.srt.arg_groups.model_overrides.gemma4.gemma4_attention_backends",
        _hook_gemma4_attention_backends,
        "AFTER",
    ),
    (
        "sglang.srt.arg_groups.model_hook.handle_model_specific_adjustments",
        _hook_handle_model_specific_adjustments,
        "AROUND",
    ),
    (
        "sglang.srt.models.qwen3_5.Qwen3_5ForCausalLM.__init__",
        _hook_qwen3_5_init,
        "AROUND",
    ),
    (
        "sglang.srt.models.qwen3_5.Qwen3_5ForCausalLM._build_embed_tokens",
        _hook_qwen3_5_build_embed_tokens,
        "AROUND",
    ),
    (
        "sglang.srt.models.qwen3_5_mtp.Qwen3_5ForCausalLMMTP.__init__",
        _hook_qwen3_5_mtp_init,
        "AROUND",
    ),
    *GDN_REPLAYSSM_HOOK_SPECS,
)


def _require_hooks_applied(patched: Collection[str]) -> None:
    """Refuse an SGLang on which any hook of ``_HOOK_SPECS`` did not apply.

    ``HookRegistry.apply_hooks`` logs a target it cannot resolve and goes on, so
    the engine would serve with SGLang's own function in that place. Every hook
    is required: each target exists in the supported release for every model, so
    an absent one means another release and never a model it does not carry.
    """
    missing = sorted({target for target, _, _ in _HOOK_SPECS} - set(patched))
    if not missing:
        return
    from tkv.integrations.sglang._resolution import _SGLANG_BASE, StaleSglangForkError

    try:
        found = importlib.metadata.version("sglang")
    except importlib.metadata.PackageNotFoundError:
        found = "of unknown version"
    raise StaleSglangForkError(
        f"The installed SGLang ({found}) does not take these TKV hooks: {', '.join(missing)}. "
        f"TKV supports SGLang {_SGLANG_BASE}; use an image built from docker/Dockerfile.sglang."
    )


def install_sglang_hooks() -> None:
    "Register TKV's runtime hooks via upstream SGLang's HookRegistry and apply them. Idempotent."
    global _HOOKS_INSTALLED
    if _HOOKS_INSTALLED:
        return
    from sglang.srt.plugins.hook_registry import HookRegistry, HookType

    for target, fn, hook_kind in _HOOK_SPECS:
        HookRegistry.register(target, fn, getattr(HookType, hook_kind))
    HookRegistry.apply_hooks()
    _require_hooks_applied(HookRegistry._patched)
    _HOOKS_INSTALLED = True
