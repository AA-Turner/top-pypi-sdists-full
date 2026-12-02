"Utilities for caching model reference distributions and measuring batch-size jitter."

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import torch
import torch.nn.functional as F

# Minimum bf16 self-jitter floor (nats) treated as measurable; clamps the
# drift-ratio denominator so a near-zero floor can't blow it up to inf.
JITTER_FLOOR_EPS_NATS = 1e-4


def ratio_vs_floor(drift_nats: float, jitter_nats: float) -> float:
    "Return drift divided by jitter, clamped to a minimum denominator."
    return float(drift_nats) / max(float(jitter_nats), JITTER_FLOOR_EPS_NATS)


@dataclass
class _RefCache:
    "Cached reference distributions and jitter statistics, stored in batch-aligned chunks."

    ref_argmax_a_chunks: list[torch.Tensor]  # [(B_i, T)] int64 cpu
    jitter_kl_chunks: list[torch.Tensor]  # [(B_i, T)] fp32 cpu — KL(refA || refB)
    jitter_argmax_b_chunks: list[torch.Tensor]  # [(B_i, T)] int64 cpu
    # full-vocab mode (topk == 0): full (B_i, T, V) fp16 log-softmax of refA.
    ref_lp_a_chunks: list[torch.Tensor] | None = None
    # top-k mode (topk > 0): ref's top-k ids + ref full-vocab logprobs at those ids.
    ref_topk_ids_chunks: list[torch.Tensor] | None = None  # [(B_i, T, k)] int32 cpu
    ref_topk_lp_chunks: list[torch.Tensor] | None = None  # [(B_i, T, k)] fp16 cpu
    topk: int = 0  # k used; 0 means full-vocab mode


def _ref_cache_key(
    *, model_path: str, input_ids: torch.Tensor, main_bs: int, jitter_bs: int, topk: int = 0
) -> str:
    "Return a stable cache key for the reference inputs and settings."
    import hashlib

    h = hashlib.sha256()
    h.update(model_path.encode())
    h.update(str(tuple(input_ids.shape)).encode())
    h.update(input_ids.cpu().to(torch.int64).numpy().tobytes()[:64])  # first 64 bytes is plenty
    h.update(f"{main_bs}_{jitter_bs}_topk{topk}".encode())
    return h.hexdigest()[:16]


def _save_ref_cache(rc: _RefCache, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(
        {
            "ref_lp_a": rc.ref_lp_a_chunks,
            "ref_argmax_a": rc.ref_argmax_a_chunks,
            "jitter_kl": rc.jitter_kl_chunks,
            "jitter_argmax_b": rc.jitter_argmax_b_chunks,
            "ref_topk_ids": rc.ref_topk_ids_chunks,
            "ref_topk_lp": rc.ref_topk_lp_chunks,
            "topk": rc.topk,
        },
        path,
    )


def _load_ref_cache(path: Path) -> _RefCache:
    obj = torch.load(path, map_location="cpu")
    return _RefCache(
        ref_lp_a_chunks=obj.get("ref_lp_a"),
        ref_argmax_a_chunks=obj["ref_argmax_a"],
        jitter_kl_chunks=obj["jitter_kl"],
        jitter_argmax_b_chunks=obj["jitter_argmax_b"],
        ref_topk_ids_chunks=obj.get("ref_topk_ids"),
        ref_topk_lp_chunks=obj.get("ref_topk_lp"),
        topk=int(obj.get("topk", 0)),
    )


def _chunked_log_softmax_cpu(logits_btv: torch.Tensor, *, chunk_t: int) -> torch.Tensor:
    "Compute log-softmax in sequence chunks and return fp16 results on CPU."
    B, T, V = logits_btv.shape
    out = torch.empty(B, T, V, dtype=torch.float16)
    for t0 in range(0, T, chunk_t):
        t1 = min(T, t0 + chunk_t)
        lp_c = F.log_softmax(logits_btv[:, t0:t1, :].float(), dim=-1).half()
        out[:, t0:t1, :] = lp_c.cpu()
        del lp_c
    return out


def _build_reference_cache(
    *,
    model,
    input_ids: torch.Tensor,
    main_batch_size: int,
    jitter_batch_size: int,
    device: str,
    topk: int = 0,
) -> _RefCache:
    "Build reference distributions and measure batch-size jitter for candidate comparisons."
    N = input_ids.shape[0]
    use_topk = topk > 0

    # MEMORY: the full-vocab fp32 log-softmax ``out.logits.float()`` over a
    # whole ``(B, T, V)`` is the largest transient in this path and grows with
    # both B and the vocabulary, so it is what OOMs the card the model is
    # already resident on. BOTH passes below compute the log-softmax in
    # T-chunks (``chunk_t``) so peak GPU fp32 is one ``(B, chunk_t, V)``
    # chunk, bounded independent of B.
    #
    # The PERSISTENT cache never holds a full ``(N, T, V)`` ref in top-k mode —
    # it keeps only the ref top-k ids + gathered full-vocab logprobs
    # (``(N, T, k)``, ~V/k smaller). The full-vocab fp16 ``lp_a`` is built only
    # TRANSIENTLY on CPU so the jitter floor can be reduced against the
    # main-batch-size refA forward (CPU RAM, not the constrained GPU), then
    # freed before return. The jitter floor MUST use refA from the main_bs
    # forward (pass A) so it differs from the jitter_bs refB forward — that
    # batch-size delta is the whole jitter source; computing both at jitter_bs
    # would collapse the floor to ~0.
    full_len = int(input_ids.shape[1])
    # The fp32 log-softmax temporary is (B, chunk_t, V) — peak GPU fp32 scales
    # with B*chunk_t, so chunk over T with a budget on B*chunk_t (not a fixed
    # chunk_t) to keep the transient bounded INDEPENDENT of batch size. The
    # model's bf16 (B, T, V) logits are already resident (unavoidable); the
    # fp32 upcast + log_softmax + topk on top must stay small. The budget is a
    # ROW count because the transient is rows × V × 4 B (fp32) × 2 (upcast +
    # softmax output) and only the row count is ours to choose -- V is the
    # model's. Setting it too low only splits the loop into more chunks, which
    # is the cheap direction; too high and the transient competes with the
    # resident logits on the same device.
    _ROW_BUDGET = 1024
    chunk_t = max(32, min(full_len, _ROW_BUDGET // max(1, max(main_batch_size, jitter_batch_size))))

    print(
        f"  ref pass A (batch_size={main_batch_size}; "
        f"{'top-k=' + str(topk) if use_topk else 'full-vocab'} ref)...",
        flush=True,
    )
    # ALWAYS build the transient full fp16 lp_a (needed for the full-vocab
    # jitter floor against the main_bs refA forward). In top-k mode we ALSO
    # derive the persistent (N, T, k) ids + logprobs from it (chunked, on CPU)
    # and free the full lp_a before returning. Preallocate ONCE (no torch.cat
    # doubling the footprint). V is taken from the first forward.
    lp_a_fp16: torch.Tensor | None = None
    topk_ids_full: torch.Tensor | None = None
    topk_lp_full: torch.Tensor | None = None
    ref_argmax_a_full = torch.empty(N, full_len, dtype=torch.int64)
    with torch.inference_mode():
        for i in range(0, N, main_batch_size):
            b = input_ids[i : i + main_batch_size]
            out = model(b, use_cache=False)
            bs_i = out.logits.shape[0]
            lp = _chunked_log_softmax_cpu(out.logits, chunk_t=chunk_t)  # (b,T,V) fp16 cpu
            if lp_a_fp16 is None:
                V = lp.shape[-1]
                lp_a_fp16 = torch.empty(N, full_len, V, dtype=torch.float16)
                if use_topk:
                    kk = min(topk, V)
                    topk_ids_full = torch.empty(N, full_len, kk, dtype=torch.int32)
                    topk_lp_full = torch.empty(N, full_len, kk, dtype=torch.float16)
            lp_a_fp16[i : i + bs_i] = lp
            ref_argmax_a_full[i : i + bs_i] = lp.argmax(dim=-1)
            if use_topk:
                # top-k over the stored fp16 lp (CPU): ids + full-vocab logprobs
                # at those ids — exactly what _per_position_kl_topk would gather
                # from a stored full-vocab ref. Renormalisation downstream is
                # therefore numerically unchanged.
                top_lp, top_ids = lp.topk(kk, dim=-1)  # (b, T, kk)
                topk_ids_full[i : i + bs_i] = top_ids.to(torch.int32)
                topk_lp_full[i : i + bs_i] = top_lp
                del top_lp, top_ids
            del out, lp
            torch.cuda.empty_cache()

    print(f"  ref pass B (batch_size={jitter_batch_size}; jitter probe)...", flush=True)
    N_in, T_in = N, full_len
    jitter_full = torch.empty(N_in, T_in, dtype=torch.float32)
    jitter_argmax_b_full = torch.empty(N_in, T_in, dtype=torch.int64)
    # The jitter floor is the FULL-vocab KL(refA‖refB), unchanged by topk mode.
    # refA comes from the stored main_bs fp16 lp_a; refB is a fresh jitter_bs
    # forward, log-softmax'd in T-chunks (peak fp32 = one (b, chunk_T, V)).
    with torch.inference_mode():
        for i in range(0, N, jitter_batch_size):
            j = min(N, i + jitter_batch_size)
            b = input_ids[i:j]
            out_b = model(b, use_cache=False)
            logits_b = out_b.logits  # (b, T, V) bf16 on GPU
            for t0 in range(0, T_in, chunk_t):
                t1 = min(T_in, t0 + chunk_t)
                lp_b_c = F.log_softmax(logits_b[:, t0:t1, :].float(), dim=-1)  # fp32 GPU
                lp_a_c = lp_a_fp16[i:j, t0:t1, :].to(logits_b.device).float()
                a_p_c = lp_a_c.exp()
                jitter_full[i:j, t0:t1] = (a_p_c * (lp_a_c - lp_b_c)).sum(dim=-1).cpu()
                jitter_argmax_b_full[i:j, t0:t1] = lp_b_c.argmax(dim=-1).cpu()
                del a_p_c, lp_a_c, lp_b_c
            del out_b, logits_b
            torch.cuda.empty_cache()
    # In top-k mode the full lp_a was only needed for the jitter floor — free it
    # now and persist ONLY the small (N, T, k) ref. In full-vocab mode persist
    # the full fp16 lp_a.
    if use_topk:
        ref_lp_a_chunks: list[torch.Tensor] | None = None
    else:
        ref_lp_a_chunks = list(lp_a_fp16.split(main_batch_size, dim=0))
    del lp_a_fp16

    # Re-chunk on the main batch size so candidates iterate the same chunks.
    ref_argmax_a_chunks = list(ref_argmax_a_full.split(main_batch_size, dim=0))
    jitter_kl_chunks = list(jitter_full.split(main_batch_size, dim=0))
    jitter_argmax_b_chunks = list(jitter_argmax_b_full.split(main_batch_size, dim=0))
    del ref_argmax_a_full, jitter_full, jitter_argmax_b_full

    ref_topk_ids_chunks = None
    ref_topk_lp_chunks = None
    if use_topk:
        ref_topk_ids_chunks = list(topk_ids_full.split(main_batch_size, dim=0))
        ref_topk_lp_chunks = list(topk_lp_full.split(main_batch_size, dim=0))
        del topk_ids_full, topk_lp_full

    overall_mean = float(torch.cat(jitter_kl_chunks).mean().item())
    overall_top1_agree = float(
        (torch.cat(jitter_argmax_b_chunks) == torch.cat(ref_argmax_a_chunks)).float().mean().item()
    )
    print(
        f"  bf16 self-jitter floor: KL={overall_mean:.4e}  top1_agree={overall_top1_agree:.4f}",
        flush=True,
    )
    if overall_mean < JITTER_FLOOR_EPS_NATS:
        print(
            f"  NOTE: jitter floor {overall_mean:.2e} is below the measurable "
            f"threshold ({JITTER_FLOOR_EPS_NATS:.0e} nats) — this model's "
            f"forwards are (near-)batch-invariant on this device. Drift "
            f"ratios will use the clamped constant denominator, i.e. the "
            f"objective degrades to scaled ABSOLUTE drift (same argmins); "
            f"drift_x / within_jitter columns are not meaningful ratios.",
            flush=True,
        )

    return _RefCache(
        ref_lp_a_chunks=ref_lp_a_chunks,
        ref_argmax_a_chunks=ref_argmax_a_chunks,
        jitter_kl_chunks=jitter_kl_chunks,
        jitter_argmax_b_chunks=jitter_argmax_b_chunks,
        ref_topk_ids_chunks=ref_topk_ids_chunks,
        ref_topk_lp_chunks=ref_topk_lp_chunks,
        topk=topk if use_topk else 0,
    )
