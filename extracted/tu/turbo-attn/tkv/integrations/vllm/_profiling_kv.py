# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Release TKV references to vLLM's CUDA-graph profiling KV cache."

from __future__ import annotations

from typing import Any

from tkv.integrations.vllm._vllm_compat import get_logger

logger = get_logger(__name__)

_INSTALLED_ATTR = "_tkv_profiling_kv_release_installed"


def _tkv_impls(runner: Any) -> list[Any]:
    "Return distinct TKV implementations found in the runner's layers."
    layers: list[Any] = []
    cc = getattr(runner, "compilation_config", None)
    ctx = getattr(cc, "static_forward_context", None) or {}
    layers.extend(ctx.values())
    model = getattr(runner, "model", None)
    if model is not None and hasattr(model, "modules"):
        layers.extend(model.modules())
    seen: dict[int, Any] = {}
    for layer in layers:
        impl = getattr(layer, "impl", None)
        if impl is not None and callable(getattr(impl, "release_engine_kv", None)):
            seen.setdefault(id(impl), impl)
    return list(seen.values())


def release_profiling_kv(runner: Any) -> int:
    "Release TKV references to profiling KV and return the number reached."
    import torch

    impls = _tkv_impls(runner)
    for impl in impls:
        impl.release_engine_kv()
    if torch.cuda.is_available() and torch.cuda.is_initialized():
        torch.cuda.empty_cache()
        logger.info(
            "TKV: released %d layers' views of the CUDA-graph profiling KV cache "
            "(torch-allocated now %.2f GiB)",
            len(impls),
            torch.cuda.memory_allocated() / 1024**3,
        )
    return len(impls)


def install_profiling_kv_release(worker: Any) -> None:
    """Idempotently wrap CUDA-graph memory profiling to release TKV's references.

    Optional: only that profile allocates the throwaway KV these references hold, so a
    runner without ``profile_cudagraph_memory`` has nothing to release.
    """
    runner = getattr(worker, "model_runner", None)
    if runner is None or getattr(runner, _INSTALLED_ATTR, False):
        return
    engine_profile = getattr(runner, "profile_cudagraph_memory", None)
    if not callable(engine_profile):
        return

    def profile_cudagraph_memory(*args: Any, **kwargs: Any) -> Any:
        try:
            return engine_profile(*args, **kwargs)
        finally:
            release_profiling_kv(runner)

    runner.profile_cudagraph_memory = profile_cudagraph_memory
    setattr(runner, _INSTALLED_ATTR, True)
