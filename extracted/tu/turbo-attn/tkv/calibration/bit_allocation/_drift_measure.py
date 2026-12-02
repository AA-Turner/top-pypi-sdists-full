# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Drift measurement helpers for bit allocation."

from __future__ import annotations

from tkv.calibration.bit_allocation._activation_cache import _ActivationCache
from tkv.calibration.bit_allocation._drift_objectives import (
    _aggregate_drift,
    _drift_from_logits,
    _ref_chunk_kwargs,
)

# ─────────────────────────── Drift measurement ──────────────────────────


def _measure_drift_full(
    *,
    model,
    input_ids,
    ref_cache,
    decode_start: int,
    batch_size: int,
    device: str,
    activation_cache: _ActivationCache | None,
    objective: str = "mean",
    return_components: bool = False,
):
    "Measures drift with a full model forward, optionally caching activations or returning per-chunk components."
    import torch

    N = input_ids.shape[0]
    if activation_cache is not None:
        n_chunks = (N + batch_size - 1) // batch_size
        activation_cache.reset(n_chunks)
        activation_cache.install()

    drifts: list = []
    try:
        with torch.inference_mode():
            for ci, i in enumerate(range(0, N, batch_size)):
                b = input_ids[i : i + batch_size]
                if activation_cache is not None:
                    activation_cache.begin_chunk(ci)
                out = model(b, use_cache=False)
                if activation_cache is not None:
                    activation_cache.end_chunk()
                drifts.append(
                    _drift_from_logits(
                        out.logits,
                        jitter_kl=ref_cache.jitter_kl_chunks[ci],
                        decode_start=decode_start,
                        device=device,
                        return_components=return_components,
                        **_ref_chunk_kwargs(ref_cache, ci),
                    )
                )
                del out
                torch.cuda.empty_cache()
    finally:
        if activation_cache is not None:
            activation_cache.remove()

    if return_components:
        # List of per-prompt (drift_nats, jitter_nats, n_tokens) tuples.
        return drifts
    return _aggregate_drift(drifts, objective)


def _measure_drift_resume(
    *,
    activation_cache: _ActivationCache,
    from_layer: int,
    ref_cache,
    decode_start: int,
    n_chunks: int,
    device: str,
    objective: str = "mean",
    capture: bool = False,
) -> float:
    "Measures drift from cached activations using configured codec hooks; optionally captures activations during the forward pass."
    import torch

    drifts: list[float] = []
    with torch.inference_mode():
        for ci in range(n_chunks):
            logits = activation_cache.resume_forward(
                ci,
                from_layer,
                capture=capture,
            )
            drifts.append(
                _drift_from_logits(
                    logits,
                    jitter_kl=ref_cache.jitter_kl_chunks[ci],
                    decode_start=decode_start,
                    device=device,
                    **_ref_chunk_kwargs(ref_cache, ci),
                )
            )
            del logits
    return _aggregate_drift(drifts, objective)


# ─────────────────────── The ``hf`` protocol backend ────────────────────


def build_calibration_backend(**kw):
    "Builds the Hugging Face calibration backend."
    from tkv.calibration.bit_allocation._hf_backend import HFCalibrationBackend

    batch = int(kw.pop("score_batch", 1))
    if batch != 1:
        raise ValueError(f"the hf backend teacher-forces one prompt at a time; score_batch={batch}")
    return HFCalibrationBackend(**kw)
