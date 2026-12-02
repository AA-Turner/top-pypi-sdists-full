# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Probe attention allocations during vLLM memory profiling."

from __future__ import annotations

from typing import Any

from tkv.config import tkv_flags
from tkv.integrations.vllm._recent_ring import _tkv_modules
from tkv.integrations.vllm._vllm_compat import get_logger
from tkv.runtime.transient_probe import AttentionProbe, probe_attention_transients

logger = get_logger(__name__)

_INSTALLED_ATTR = "_tkv_profile_attention_installed"


def probe_vllm_attention(worker: Any, model: Any) -> list[AttentionProbe]:
    "Probe each distinct attention geometry used by codec layers."
    vc = worker.vllm_config
    sc, mc = vc.scheduler_config, vc.model_config
    spec = getattr(vc, "speculative_config", None)
    drafts = int(getattr(spec, "num_speculative_tokens", 0) or 0) if spec is not None else 0
    cores: dict[tuple, Any] = {}
    for module, impl in _tkv_modules(model):
        impl._ensure_one_time_init(module)
        core = impl._get_core(worker.device)
        ops = getattr(impl, "_ops", None)
        key = (
            int(core._num_heads),
            int(core._num_kv_heads),
            int(core._head_size),
            int(core._k_bw),
            int(core._v_bw),
            bool(getattr(core, "_fuse_oscar", False)),
            bool(getattr(ops, "vq_mode_k", False)),
            bool(getattr(ops, "vq_mode_v", False)),
        )
        cores.setdefault(key, core)
    probes = []
    for (h_q, h_kv, d, k_bw, v_bw, oscar, vq_k, vq_v), _core in cores.items():
        probes.append(
            probe_attention_transients(
                device=worker.device,
                dtype=mc.dtype,
                num_q_heads=h_q,
                num_kv_heads=h_kv,
                head_dim=d,
                page_size=int(vc.cache_config.block_size),
                k_bits=k_bw,
                v_bits=v_bw,
                max_num_seqs=int(sc.max_num_seqs),
                max_num_batched_tokens=int(sc.max_num_batched_tokens),
                max_model_len=int(mc.max_model_len),
                hidden_size=int(mc.get_hidden_size()),
                mtp_rows=1 + drafts,
                oscar=oscar,
                vq_k=vq_k,
                vq_v=vq_v,
            )
        )
    return probes


def install_profile_attention(worker: Any, model: Any) -> None:
    "Wrap the model runner's profile_run with an attention probe."
    runner = getattr(worker, "model_runner", None)
    if runner is None or getattr(runner, _INSTALLED_ATTR, False):
        return
    if not tkv_flags().profile_attention:
        logger.info("TKV: attention profiling disabled (TKV_PROFILE_ATTENTION=0)")
        return
    engine_profile_run = runner.profile_run

    def profile_run(*args: Any, **kwargs: Any) -> Any:
        result = engine_profile_run(*args, **kwargs)
        try:
            probes = probe_vllm_attention(worker, model)
        except Exception as e:  # noqa: BLE001 - a probe must never break a servable boot
            logger.warning(
                "TKV: attention profiling failed (%s); the KV pool is sized without the "
                "attention kernels' own allocations",
                e,
            )
            return result
        for probe in probes:
            logger.info(
                "TKV attention profiled inside the engine's memory profile: %s", probe.describe()
            )
        return result

    runner.profile_run = profile_run
    setattr(runner, _INSTALLED_ATTR, True)
