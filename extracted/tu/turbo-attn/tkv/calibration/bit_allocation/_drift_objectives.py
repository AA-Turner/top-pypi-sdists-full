# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Objective functions for bit-allocation drift and KL scoring."

from __future__ import annotations

from ._const import TOPK


def _per_position_kl_topk(ref_lp, cand_logits_slice, *, k: int, chunk_t: int = 512):
    "Compute per-position KL on the reference distribution's top-k support."
    import torch
    import torch.nn.functional as F

    B, T, V = ref_lp.shape
    kk = min(k, V)
    out_chunks: list[torch.Tensor] = []
    for s in range(0, T, chunk_t):
        e = min(s + chunk_t, T)
        ref_lp_c = ref_lp[:, s:e, :].float()
        cand_c = cand_logits_slice[:, s:e, :].float()
        _, topk_ids = ref_lp_c.topk(kk, dim=-1)  # (B, c, kk)
        ref_sub = torch.gather(ref_lp_c, -1, topk_ids)  # full-vocab logprobs
        cand_sub = torch.gather(cand_c, -1, topk_ids)  # raw logits
        ref_sub = F.log_softmax(ref_sub, dim=-1)
        cand_sub = F.log_softmax(cand_sub, dim=-1)
        ref_p = ref_sub.exp()
        out_chunks.append((ref_p * (ref_sub - cand_sub)).sum(dim=-1))
        del ref_lp_c, cand_c, topk_ids, ref_sub, cand_sub, ref_p
    return torch.cat(out_chunks, dim=1)


def _per_position_kl_topk_stored(
    ref_topk_ids, ref_topk_lp, cand_logits_slice, *, chunk_t: int = 512
):
    "Compute per-position top-k KL using cached reference token IDs and log-probabilities."
    import torch
    import torch.nn.functional as F

    B, T, kk = ref_topk_ids.shape
    out_chunks: list[torch.Tensor] = []
    for s in range(0, T, chunk_t):
        e = min(s + chunk_t, T)
        ids_c = ref_topk_ids[:, s:e, :].long()  # (B, c, kk)
        ref_sub = ref_topk_lp[:, s:e, :].float()  # full-vocab logprobs at ids
        cand_c = cand_logits_slice[:, s:e, :].float()
        cand_sub = torch.gather(cand_c, -1, ids_c)  # raw cand logits at ref ids
        ref_sub = F.log_softmax(ref_sub, dim=-1)
        cand_sub = F.log_softmax(cand_sub, dim=-1)
        ref_p = ref_sub.exp()
        out_chunks.append((ref_p * (ref_sub - cand_sub)).sum(dim=-1))
        del ids_c, ref_sub, cand_c, cand_sub, ref_p
    return torch.cat(out_chunks, dim=1)


def _drift_from_logits(
    cand_logits,
    *,
    ref_lp_a=None,
    ref_topk_ids=None,
    ref_topk_lp=None,
    jitter_kl,
    decode_start: int,
    device: str,
    return_components: bool = False,
):
    "Compute the decode-weighted drift ratio from candidate logits and reference data."
    import torch
    import torch.nn.functional as F

    from tkv.calibration.empirical_anchor import _per_position_kl

    use_topk = TOPK > 0
    use_stored_topk = ref_topk_ids is not None and ref_topk_lp is not None
    if use_stored_topk and not use_topk:
        raise RuntimeError(
            "stored top-k ref supplied but TKV_SOLVER_TOPK=0 (full-vocab KL); "
            "the ref cache and the KL definition disagree. Rebuild the ref "
            "cache with TKV_SOLVER_TOPK>0 or run the full-vocab path."
        )
    if not use_stored_topk and ref_lp_a is None:
        raise RuntimeError(
            "_drift_from_logits needs either ref_lp_a (full-vocab) or "
            "(ref_topk_ids, ref_topk_lp) (stored top-k); both are None."
        )

    # MEMORY (OUTCOME-NEUTRAL): only decode positions [ds:] feed the ratio
    # below, but a log_softmax over the full [B,T,V] fp32 logits is the largest
    # transient here and can OOM the last pipeline GPU. Slice to decode
    # positions BEFORE the fp32 upcast — identical result, since prefill
    # positions are discarded either way.
    B_cand = cand_logits.shape[0]
    T_full = cand_logits.shape[1]
    # Bound the per-position-KL fp32 temporary (B, chunk_t, V) independent of
    # batch size: the candidate logits gather/log-softmax peaks at B*chunk_t
    # rows of fp32, so budget B*chunk_t (~1024 rows) rather than a fixed
    # chunk_t. Outcome-neutral (log-softmax is per-position).
    kl_chunk_t = max(32, 1024 // max(1, B_cand))
    ds = max(0, min(decode_start, T_full))
    if ds < T_full:
        if use_stored_topk:
            drift_kl = _per_position_kl_topk_stored(
                ref_topk_ids[:, ds:, :].to(device),
                ref_topk_lp[:, ds:, :].to(device),
                cand_logits[:, ds:, :].to(device),
                chunk_t=kl_chunk_t,
            )  # (B, dec_len)
        elif use_topk:
            ref_lp = ref_lp_a[:, ds:, :].to(device)
            drift_kl = _per_position_kl_topk(
                ref_lp,
                cand_logits[:, ds:, :].to(device),
                k=TOPK,
                chunk_t=kl_chunk_t,
            )  # (B, dec_len)
        else:
            ref_lp = ref_lp_a[:, ds:, :].to(device)
            # cand_logits lives on the lm_head's device, which under a real
            # multi-GPU device_map=auto shard is NOT `device` (it's the last
            # pipeline GPU). Move it to `device` like every other KL branch
            # does — otherwise _per_position_kl mixes cuda:0 and cuda:N tensors.
            cand_lp = F.log_softmax(cand_logits[:, ds:, :].to(device).float(), dim=-1)
            drift_kl = _per_position_kl(ref_lp, cand_lp)  # (B, dec_len)
        jitter_kl_d = jitter_kl[:, ds:].to(device)  # (B, dec_len)
        dec_len = drift_kl.shape[1]
        w = torch.arange(dec_len, device=drift_kl.device, dtype=torch.float32) + 1
        w = w / w.sum()
        drift_dec_w = float((drift_kl * w).sum(dim=-1).mean().item())
        jitter_dec_w = float((jitter_kl_d * w).sum(dim=-1).mean().item())
    else:
        if use_stored_topk:
            drift_kl = _per_position_kl_topk_stored(
                ref_topk_ids.to(device),
                ref_topk_lp.to(device),
                cand_logits.to(device),
                chunk_t=kl_chunk_t,
            )
        elif use_topk:
            ref_lp = ref_lp_a.to(device)
            drift_kl = _per_position_kl_topk(
                ref_lp,
                cand_logits.to(device),
                k=TOPK,
                chunk_t=kl_chunk_t,
            )
        else:
            ref_lp = ref_lp_a.to(device)
            cand_lp = F.log_softmax(cand_logits.to(device).float(), dim=-1)
            drift_kl = _per_position_kl(ref_lp, cand_lp)
        jitter_kl_d = jitter_kl.to(device)
        drift_dec_w = float(drift_kl.mean().item())
        jitter_dec_w = float(jitter_kl_d.mean().item())
    if return_components:
        # Raw pooled components for the absolute-mbits/tok measurement path:
        # UNIFORM per-token mean over the decode region (no linear ramp — the
        # ramp is an objective-only weighting, dropped here for a defensible
        # average) + token count, so the caller can pool ΣKL/Σtokens across
        # prompts (NOT mean-of-per-prompt-ratios).
        return (
            float(drift_kl.mean().item()),
            float(jitter_kl_d.mean().item()),
            int(drift_kl.numel()),
        )
    # Clamped-floor division (see ratio_vs_floor): guards against a ~0 or
    # negative jitter floor that would otherwise make the ratio inf.
    from tkv.calibration._ref_cache import ratio_vs_floor

    return ratio_vs_floor(drift_dec_w, jitter_dec_w)


def _ref_chunk_kwargs(ref_cache, ci: int) -> dict:
    "Select reference-source arguments for a drift calculation from a cache chunk."
    topk_ids = getattr(ref_cache, "ref_topk_ids_chunks", None)
    topk_lp = getattr(ref_cache, "ref_topk_lp_chunks", None)
    if topk_ids is not None and topk_lp is not None:
        return {"ref_topk_ids": topk_ids[ci], "ref_topk_lp": topk_lp[ci]}
    return {"ref_lp_a": ref_cache.ref_lp_a_chunks[ci]}


def _aggregate_drift(per_prompt: list[float], objective: str) -> float:
    "Aggregate per-prompt drift values according to the selected objective."
    if not per_prompt:
        raise ValueError("per_prompt list is empty")
    if objective == "mean":
        return float(sum(per_prompt) / len(per_prompt))
    if objective.startswith("worst_p") or objective.startswith("hybrid_p"):
        prefix, pct_str = objective.split("_p", 1)
        try:
            pct = int(pct_str)
        except ValueError as e:
            raise ValueError(f"bad objective {objective!r}") from e
        if not 1 <= pct <= 100:
            raise ValueError(f"<obj>_p<pct> needs pct in [1,100], got {pct}")
        s = sorted(per_prompt, reverse=True)
        k = max(1, (len(s) * pct + 99) // 100)  # ceil(N * pct/100)
        worst_k_mean = sum(s[:k]) / k
        if prefix == "worst":
            return float(worst_k_mean)
        # "hybrid": equal-weight mean of the full basket and the tail
        full_mean = sum(per_prompt) / len(per_prompt)
        return float(0.5 * full_mean + 0.5 * worst_k_mean)
    raise ValueError(
        f"unknown objective {objective!r}; expected 'mean', 'worst_p<pct>', or 'hybrid_p<pct>'"
    )
