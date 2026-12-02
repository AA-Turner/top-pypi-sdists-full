"Evaluates candidate cache allocations against a bf16 reference."

from __future__ import annotations

import json
import time
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import torch
import torch.nn.functional as F

from tkv.bit_allocator import bytes_per_token_per_layer
from tkv.bundle.parse import ServedCalibration
from tkv.calibration._corpus import _build_long_prompts
from tkv.calibration._ref_cache import (
    JITTER_FLOOR_EPS_NATS,
    _build_reference_cache,
    _chunked_log_softmax_cpu,
    _load_ref_cache,
    _ref_cache_key,
    _RefCache,
    _save_ref_cache,
    ratio_vs_floor,
)
from tkv.codec import TkvCodec

# The bf16 self-jitter reference cache (datatype + key/save/load + chunked CPU
# log-softmax + the two-pass builder) lives in ``_ref_cache.py``. It is
# re-exported here unchanged so callers that import these names from
# ``empirical_anchor`` (bit_allocation_solver, the ad-hoc scripts)
# keep working. ``_per_position_kl`` STAYS in this module — it is the canonical
# drift-KL the solver's ``_drift_objectives`` reuses.
__all__ = [
    "CandidateSpec",
    "JITTER_FLOOR_EPS_NATS",
    "_RefCache",
    "_ref_cache_key",
    "_save_ref_cache",
    "_load_ref_cache",
    "_chunked_log_softmax_cpu",
    "_build_reference_cache",
    "_per_position_kl",
    "evaluate_candidate",
    "evaluate_candidates",
    "main",
    "ratio_vs_floor",
]

# ── Candidate spec ───────────────────────────────────────────────────────


@dataclass
class CandidateSpec:
    """An allocation candidate to evaluate."""

    label: str
    layers: dict[str, tuple[int, int]]  # layer_id (str) -> (k_bits, v_bits)
    source: str  # how it was generated (solver / uniform / hand-picked / …)
    notes: dict[str, Any] = field(default_factory=dict)

    def total_bytes_per_token(self, *, head_dim: int | Mapping[str, int], num_kv_heads: int) -> int:
        "Calculate total bytes per token for this allocation."
        return sum(
            bytes_per_token_per_layer(
                k,
                v,
                head_dim[lid] if isinstance(head_dim, Mapping) else head_dim,
                num_kv_heads,
            )
            for lid, (k, v) in self.layers.items()
        )

    def hist(self) -> dict:
        return dict(sorted(Counter(self.layers.values()).items()))


def _candidate_layer_dims(
    served: ServedCalibration, candidate: CandidateSpec, default_dim: int
) -> dict[str, int]:
    "Return head dimensions for the candidate's layers."
    from tkv.bundle.schema import layer_head_dim

    return {lid: layer_head_dim(served.store, lid) for lid in candidate.layers}


# ── Codec hook (one per (k_proj | v_proj) per layer for the duration) ────


def scalar_roundtrip(codec: TkvCodec, flat: torch.Tensor, *, is_k: bool) -> torch.Tensor:
    "Roundtrip a batch through the codec in its fitted basis; return fp32."
    side = "k" if is_k else "v"
    compress = codec.compress_k if is_k else codec.compress_v
    decompress = codec.decompress_k if is_k else codec.decompress_v
    pre = getattr(codec, f"oscar_pre_{side}", None)
    if pre is None:
        return decompress(*compress(flat)).float()
    from tkv.runtime.rotation import _oscar_matmul

    s = getattr(codec, f"{side}_per_channel_scale").to(device=flat.device, dtype=torch.float32)
    pre = pre.to(device=flat.device, dtype=torch.float32)
    y = _oscar_matmul(flat.float() / s, pre) * s
    y_hat = decompress(*compress(y)).float().reshape(y.shape)
    return _oscar_matmul(y_hat / s, pre.transpose(-1, -2).contiguous()) * s


class _AllocationKVHook:
    "Roundtrip a projection output through its allocated codec."

    __slots__ = ("codec", "num_kv_heads", "head_dim", "is_k", "fresh_window")

    def __init__(
        self,
        codec: TkvCodec,
        num_kv_heads: int,
        head_dim: int,
        is_k: bool,
        fresh_window: int = 0,
    ):
        self.codec = codec
        self.num_kv_heads = num_kv_heads
        self.head_dim = head_dim
        self.is_k = is_k
        self.fresh_window = int(fresh_window)

    def __call__(self, _module, _inputs, output):
        B, T, HD = output.shape
        if self.fresh_window > 0 and T <= self.fresh_window:
            return output
        flat = output.reshape(-1, self.num_kv_heads, self.head_dim)
        dt = flat.dtype
        # device_map="auto" puts layers on different devices (cuda:0,
        # cuda:1, or cpu via accelerate's offload hooks). The codec was
        # built on one device — Triton can't dereference a tensor whose
        # pointer lives elsewhere. Move flat to the codec's device for
        # the round-trip, then back so the model's residual add sees
        # the same device the layer was producing on.
        orig_device = flat.device
        codec_device = self.codec.k_centroids.device if self.is_k else self.codec.v_centroids.device
        if orig_device != codec_device:
            flat = flat.to(codec_device)
        recovered = scalar_roundtrip(self.codec, flat, is_k=self.is_k).to(dt)
        if recovered.device != orig_device:
            recovered = recovered.to(orig_device)
        out = recovered.reshape(B, T, HD)
        if self.fresh_window > 0:
            out[:, T - self.fresh_window :, :] = output[:, T - self.fresh_window :, :]
        return out


def _build_layer_codec(
    *,
    served: ServedCalibration,
    layer_id: str,
    k_bits: int,
    v_bits: int,
    head_dim: int,
    device: str,
) -> tuple[TkvCodec, TkvCodec]:
    "Build the codecs serving a layer at the requested bit widths."
    from tkv.bundle.schema import layer_head_dim
    from tkv.runtime.calibration import apply_calibration_to_ops

    # Mixed-head-dim models (gemma-4: sliding layers at 256, full-attn at
    # 512) record the true dim per layer; the model-level one only holds
    # for uniform-dim models.
    head_dim = layer_head_dim(served.store, str(layer_id))
    codec = TkvCodec(
        head_dim=head_dim,
        bit_width=int(k_bits),
        v_bit_width=int(v_bits) if int(v_bits) != int(k_bits) else None,
        seed=42,
        device=device,
    )
    codec.to(device)
    status = apply_calibration_to_ops(
        served, int(layer_id), codec, k_bw=int(k_bits), v_bw=int(v_bits), head_size=head_dim
    )
    if status != "applied":
        raise RuntimeError(f"layer {layer_id} K{k_bits}V{v_bits}: calibration {status!r}")
    return codec, codec


# ── Per-candidate evaluation ─────────────────────────────────────────────


def _per_position_kl(
    a_logprobs: torch.Tensor,
    b_logprobs: torch.Tensor,
    *,
    chunk_t: int = 512,
) -> torch.Tensor:
    """Per-(sample, position) KL(a || b). Chunked along T to keep the
    intermediate (B, chunk_t, V) tensor small.
    Returns (B, T) tensor on whatever device the inputs share.
    """
    B, T, V = a_logprobs.shape
    out_chunks: list[torch.Tensor] = []
    for s in range(0, T, chunk_t):
        e = min(s + chunk_t, T)
        a_lp = a_logprobs[:, s:e, :].float()
        b_lp = b_logprobs[:, s:e, :].float()
        a_p = a_lp.exp()
        out_chunks.append((a_p * (a_lp - b_lp)).sum(dim=-1))
        del a_lp, b_lp, a_p
    return torch.cat(out_chunks, dim=1)


def _confidence_weighted_topk_agree(
    cand_logprobs: torch.Tensor,
    ref_logprobs: torch.Tensor,
    *,
    k: int,
    confidence_floor: float = 0.05,
    chunk_t: int = 512,
) -> float:
    "Compute confidence-weighted top-k agreement with the reference."
    B, T, V = ref_logprobs.shape
    in_topk_w_sum = 0.0
    w_sum = 0.0
    for s in range(0, T, chunk_t):
        e = min(s + chunk_t, T)
        ref_p_chunk = ref_logprobs[:, s:e, :].float().exp()
        ref_top1_p, ref_topk = ref_p_chunk.topk(k, dim=-1)
        ref_top1_w = ref_top1_p[..., 0]
        cand_top1 = cand_logprobs[:, s:e, :].argmax(dim=-1)
        in_topk = (ref_topk == cand_top1.unsqueeze(-1)).any(dim=-1).float()
        weights = ref_top1_w.clamp_min(confidence_floor)
        in_topk_w_sum += float((in_topk * weights).sum().item())
        w_sum += float(weights.sum().item())
        del ref_p_chunk, ref_top1_p, ref_topk, ref_top1_w, cand_top1, in_topk, weights
    return in_topk_w_sum / max(w_sum, 1e-12)


def _drift_vs_jitter(
    cand_logprobs: torch.Tensor,
    ref_logprobs: torch.Tensor,
    jitter_kl: torch.Tensor,
    ref_argmax: torch.Tensor,
    cand_argmax: torch.Tensor,
    jitter_argmax_b: torch.Tensor,
    *,
    decode_start: int,
) -> dict[str, float]:
    "Compute drift and reference-jitter metrics for one batch."
    drift_kl = _per_position_kl(ref_logprobs, cand_logprobs)  # (B, T)

    B, T = drift_kl.shape
    ds = max(0, min(decode_start, T))

    if ds < T:
        dec_len = T - ds
        w = torch.arange(dec_len, device=drift_kl.device, dtype=torch.float32) + 1
        w = w / w.sum()
        drift_dec_w = float((drift_kl[:, ds:] * w).sum(dim=-1).mean().item())
        jitter_dec_w = float((jitter_kl[:, ds:] * w).sum(dim=-1).mean().item())
    else:
        drift_dec_w = float(drift_kl.mean().item())
        jitter_dec_w = float(jitter_kl.mean().item())

    drift_full = float(drift_kl.mean().item())
    jitter_full = float(jitter_kl.mean().item())

    # Within-jitter rate (per-position elementwise)
    within = (drift_kl <= jitter_kl).float()
    if ds < T:
        within_dec = float(within[:, ds:].mean().item())
    else:
        within_dec = float(within.mean().item())
    within_full = float(within.mean().item())

    agree_full = float((cand_argmax == ref_argmax).float().mean().item())
    jitter_agree_full = float((jitter_argmax_b == ref_argmax).float().mean().item())
    if ds < T:
        agree_dec = float((cand_argmax[:, ds:] == ref_argmax[:, ds:]).float().mean().item())
        jitter_agree_dec = float(
            (jitter_argmax_b[:, ds:] == ref_argmax[:, ds:]).float().mean().item()
        )
    else:
        agree_dec = agree_full
        jitter_agree_dec = jitter_agree_full

    # Confidence-weighted top-k agreement: sharper than raw top-1 because
    # it ignores positions where bf16 itself is uncertain (linguistic
    # ties, near-equal alternatives) and concentrates signal on the
    # positions where bf16 has a clear preference.
    top3_conf_full = _confidence_weighted_topk_agree(cand_logprobs, ref_logprobs, k=3)
    top1_conf_full = _confidence_weighted_topk_agree(cand_logprobs, ref_logprobs, k=1)
    if ds < drift_kl.shape[1]:
        top3_conf_dec = _confidence_weighted_topk_agree(
            cand_logprobs[:, ds:], ref_logprobs[:, ds:], k=3
        )
        top1_conf_dec = _confidence_weighted_topk_agree(
            cand_logprobs[:, ds:], ref_logprobs[:, ds:], k=1
        )
    else:
        top3_conf_dec = top3_conf_full
        top1_conf_dec = top1_conf_full

    return {
        "kld_full": drift_full,
        "kld_decode_w": drift_dec_w,
        "kld_jitter_full": jitter_full,
        "kld_jitter_decode_w": jitter_dec_w,
        # Clamped-floor ratios (never inf on a batch-invariant model whose
        # jitter floor is ~0/negative) — see _ref_cache.ratio_vs_floor.
        "drift_ratio_full": ratio_vs_floor(drift_full, jitter_full),
        "drift_ratio_decode_w": ratio_vs_floor(drift_dec_w, jitter_dec_w),
        "frac_within_jitter_full": within_full,
        "frac_within_jitter_decode": within_dec,
        "top1_agree_full": agree_full,
        "top1_agree_decode": agree_dec,
        "jitter_top1_agree_full": jitter_agree_full,
        "jitter_top1_agree_decode": jitter_agree_dec,
        "top1_conf_w_full": top1_conf_full,
        "top1_conf_w_decode": top1_conf_dec,
        "top3_conf_w_full": top3_conf_full,
        "top3_conf_w_decode": top3_conf_dec,
    }


def evaluate_candidate(
    *,
    served: ServedCalibration,
    model,
    layer_modules: dict[int, Any],
    candidate: CandidateSpec,
    input_ids: torch.Tensor,
    head_dim: int,
    num_kv_heads: int,
    decode_start: int,
    batch_size: int,
    device: str,
    ref_cache: _RefCache,
) -> dict[str, Any]:
    "Evaluate an allocation and report drift from the bf16 reference."
    layer_dims = _candidate_layer_dims(served, candidate, head_dim)
    handles: list[Any] = []
    codecs: list[Any] = []  # keep refs alive

    accum: dict[str, list[float]] = {}

    try:
        for lid_str, (kb, vb) in candidate.layers.items():
            lid = int(lid_str)
            module = layer_modules.get(lid)
            if module is None:
                continue
            k_codec, v_codec = _build_layer_codec(
                served=served,
                layer_id=lid_str,
                k_bits=kb,
                v_bits=vb,
                head_dim=head_dim,
                device=device,
            )
            codecs.extend([k_codec, v_codec])
            k_proj = getattr(module, "k_proj", None)
            v_proj = getattr(module, "v_proj", None)
            if k_proj is None or v_proj is None:
                continue
            # Hook reshape must use the LAYER's dim on mixed-dim models —
            # same resolution _build_layer_codec applies for the codec; the
            # model-level head_dim would mis-reshape 512-dim projections.
            layer_dim = layer_dims[lid_str]
            k_hook = _AllocationKVHook(k_codec, num_kv_heads, layer_dim, is_k=True)
            v_hook = _AllocationKVHook(v_codec, num_kv_heads, layer_dim, is_k=False)
            handles.append(k_proj.register_forward_hook(k_hook))
            handles.append(v_proj.register_forward_hook(v_hook))

        t0 = time.time()
        with torch.inference_mode():
            for ci, i in enumerate(range(0, input_ids.shape[0], batch_size)):
                b = input_ids[i : i + batch_size]
                out = model(b, use_cache=False)
                cand_lp = F.log_softmax(out.logits.float(), dim=-1)
                cand_argmax = cand_lp.argmax(dim=-1)
                ref_lp_a = ref_cache.ref_lp_a_chunks[ci].to(device)
                ref_argmax_a = ref_cache.ref_argmax_a_chunks[ci].to(device)
                jitter_kl = ref_cache.jitter_kl_chunks[ci].to(device)
                jitter_argmax_b = ref_cache.jitter_argmax_b_chunks[ci].to(device)
                m = _drift_vs_jitter(
                    cand_lp,
                    ref_lp_a,
                    jitter_kl,
                    ref_argmax_a,
                    cand_argmax,
                    jitter_argmax_b,
                    decode_start=decode_start,
                )
                for k, v in m.items():
                    accum.setdefault(k, []).append(v)
                del out, cand_lp, cand_argmax, ref_lp_a, ref_argmax_a, jitter_kl, jitter_argmax_b
                torch.cuda.empty_cache()
        elapsed = time.time() - t0

    finally:
        for h in handles:
            h.remove()

    avg = {k: float(sum(v) / len(v)) for k, v in accum.items()}
    return {
        "label": candidate.label,
        "source": candidate.source,
        **avg,
        "total_bytes_per_token": candidate.total_bytes_per_token(
            head_dim=layer_dims, num_kv_heads=num_kv_heads
        ),
        "hist": {f"{k}_{v}": cnt for (k, v), cnt in candidate.hist().items()},
        "elapsed_s": elapsed,
        "notes": candidate.notes,
    }


# ── End-to-end driver ────────────────────────────────────────────────────


def evaluate_candidates(
    *,
    served: ServedCalibration,
    model_path: str,
    candidates: list[CandidateSpec],
    prefill_len: int = 1024,
    decode_len: int = 1024,
    num_prompts: int = 4,
    batch_size: int = 2,
    jitter_batch_size: int | None = None,
    device: str = "cuda",
    cache_dir: Path | None = None,
) -> list[dict[str, Any]]:
    "Evaluate and rank allocations by decode-weighted drift versus a bf16 reference."
    from transformers import AutoConfig, AutoModelForCausalLM, AutoTokenizer

    config = AutoConfig.from_pretrained(model_path, trust_remote_code=True)
    text_cfg = config.to_dict().get("text_config", config.to_dict())
    num_kv_heads = text_cfg.get("num_key_value_heads") or text_cfg.get("num_attention_heads", 8)
    num_heads = text_cfg.get("num_attention_heads", num_kv_heads)
    head_dim = (
        text_cfg.get("head_dim")
        or (text_cfg["hidden_size"] // num_heads if "hidden_size" in text_cfg else None)
        or served.model["head_dim"]
    )

    print(f"Loading {model_path} (sdpa, bf16)...", flush=True)
    tokenizer = AutoTokenizer.from_pretrained(model_path, trust_remote_code=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    model = AutoModelForCausalLM.from_pretrained(
        model_path,
        device_map=device,
        trust_remote_code=True,
        attn_implementation="sdpa",
        dtype=torch.bfloat16,
    ).eval()

    # Map layer_idx -> self_attn module
    kv_layer_ids = {int(k) for k in served.layers()}
    layer_modules: dict[int, Any] = {}
    for name, mod in model.named_modules():
        if "self_attn" not in name:
            continue
        parts = name.split(".")
        for i, p in enumerate(parts):
            if p == "layers" and i + 1 < len(parts) and parts[i + 1].isdigit():
                idx = int(parts[i + 1])
                if idx in kv_layer_ids and hasattr(mod, "k_proj") and hasattr(mod, "v_proj"):
                    layer_modules[idx] = mod
                break
    print(f"  discovered {len(layer_modules)} KV attention layers", flush=True)

    full_len = prefill_len + decode_len
    print(
        f"Building probe corpus: {num_prompts} × {full_len} (prefill {prefill_len} + decode {decode_len})...",
        flush=True,
    )
    input_ids = _build_long_prompts(tokenizer, num_prompts, full_len, device)
    print(f"  input_ids: {tuple(input_ids.shape)}", flush=True)

    if jitter_batch_size is None:
        jitter_batch_size = max(1, batch_size // 2) if batch_size > 1 else 1
    if jitter_batch_size == batch_size:
        # Pad/shrink so the two passes use truly different batch sizes —
        # otherwise the two passes can be byte-identical and jitter floor
        # collapses to 0.
        jitter_batch_size = max(1, batch_size + (1 if batch_size == 1 else -1))

    cache_path: Path | None = None
    if cache_dir is not None:
        key = _ref_cache_key(
            model_path=model_path,
            input_ids=input_ids,
            main_bs=batch_size,
            jitter_bs=jitter_batch_size,
        )
        cache_path = cache_dir / f"refcache_{key}.pt"
    if cache_path is not None and cache_path.exists():
        print(f"Loading cached bf16 jitter floor from {cache_path}...", flush=True)
        ref_cache = _load_ref_cache(cache_path)
        # Sanity-print the cached jitter
        jk_overall = float(torch.cat(ref_cache.jitter_kl_chunks).mean().item())
        agree_overall = float(
            (
                torch.cat(ref_cache.jitter_argmax_b_chunks)
                == torch.cat(ref_cache.ref_argmax_a_chunks)
            )
            .float()
            .mean()
            .item()
        )
        print(
            f"  cached self-jitter floor: KL={jk_overall:.4e}  top1_agree={agree_overall:.4f}",
            flush=True,
        )
    else:
        print(
            f"Building bf16 self-jitter floor (main_bs={batch_size}, jitter_bs={jitter_batch_size})...",
            flush=True,
        )
        ref_cache = _build_reference_cache(
            model=model,
            input_ids=input_ids,
            main_batch_size=batch_size,
            jitter_batch_size=jitter_batch_size,
            device=device,
        )
        if cache_path is not None:
            _save_ref_cache(ref_cache, cache_path)
            print(f"  cached refA + jitter floor → {cache_path}", flush=True)

    results: list[dict[str, Any]] = []
    for i, cand in enumerate(candidates, 1):
        cand_bytes = cand.total_bytes_per_token(
            head_dim=_candidate_layer_dims(served, cand, head_dim),
            num_kv_heads=num_kv_heads,
        )
        print(
            f"\n[{i}/{len(candidates)}] {cand.label}  bytes={cand_bytes}  hist={cand.hist()}",
            flush=True,
        )
        try:
            r = evaluate_candidate(
                served=served,
                model=model,
                layer_modules=layer_modules,
                candidate=cand,
                input_ids=input_ids,
                head_dim=head_dim,
                num_kv_heads=num_kv_heads,
                decode_start=prefill_len,
                batch_size=batch_size,
                device=device,
                ref_cache=ref_cache,
            )
        except Exception as e:
            import traceback

            traceback.print_exc()
            r = {
                "label": cand.label,
                "source": cand.source,
                "error": str(e),
                "kld_decode_w": float("inf"),
                "drift_ratio_decode_w": float("inf"),
            }
        results.append(r)
        print(
            f"  KL_dec={r.get('kld_decode_w', float('nan')):.4e}  "
            f"jitter_dec={r.get('kld_jitter_decode_w', float('nan')):.4e}  "
            f"ratio_dec={r.get('drift_ratio_decode_w', float('nan')):.2f}  "
            f"top1_dec={r.get('top1_agree_decode', float('nan')):.4f} "
            f"(jitter top1={r.get('jitter_top1_agree_decode', float('nan')):.4f})  "
            f"within_jitter_dec={r.get('frac_within_jitter_decode', float('nan')):.3f}",
            flush=True,
        )

    results.sort(key=lambda r: r.get("drift_ratio_decode_w", float("inf")))
    return results


# ── CLI ──────────────────────────────────────────────────────────────────


def main() -> None:
    "Evaluate candidate allocations from a JSON file and rank them by drift."
    import argparse

    ap = argparse.ArgumentParser(description=main.__doc__)
    ap.add_argument(
        "--store",
        required=True,
        type=Path,
        help="Calibration store (the basis served is TKV_CALIBRATION_BASIS, or its only one).",
    )
    ap.add_argument(
        "--model", required=True, type=str, help="Path to the HuggingFace model directory."
    )
    ap.add_argument(
        "--candidates",
        required=True,
        type=Path,
        help="JSON file of candidate specs (see module docstring).",
    )
    ap.add_argument("--prefill-len", type=int, default=1024)
    ap.add_argument("--decode-len", type=int, default=1024)
    ap.add_argument("--num-prompts", type=int, default=4)
    ap.add_argument("--batch-size", type=int, default=2)
    ap.add_argument("--device", default="cuda")
    ap.add_argument(
        "--cache-dir",
        type=Path,
        default=Path("/tmp/tkv-anchor-cache"),
        help="Cache dir for bf16 refA + jitter floor across re-runs. Pass '' to disable.",
    )
    ap.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Optional JSON path to dump rankings.",
    )
    args = ap.parse_args()

    from tkv.runtime.calibration import load_calibration_file

    served = load_calibration_file(str(args.store))
    if served is None:
        raise SystemExit(f"no calibration store at {args.store}")
    cand_raw = json.loads(args.candidates.read_text())
    candidates: list[CandidateSpec] = []
    for c in cand_raw:
        candidates.append(
            CandidateSpec(
                label=str(c["label"]),
                layers={str(lid): (int(kv[0]), int(kv[1])) for lid, kv in c["layers"].items()},
                source=str(c.get("source", "external")),
                notes=dict(c.get("notes") or {}),
            )
        )
    print(
        f"Evaluating {len(candidates)} candidates: {[c.label for c in candidates]}",
        flush=True,
    )

    rankings = evaluate_candidates(
        served=served,
        model_path=args.model,
        candidates=candidates,
        prefill_len=args.prefill_len,
        decode_len=args.decode_len,
        num_prompts=args.num_prompts,
        batch_size=args.batch_size,
        device=args.device,
        cache_dir=args.cache_dir if str(args.cache_dir) else None,
    )

    print(
        "\n=== Empirical anchor rankings (lower drift_ratio = closer to bf16) ===",
        flush=True,
    )
    hdr = (
        f"{'rank':<5} {'label':<32} {'KL_dec':<11} {'jitter_dec':<11} "
        f"{'ratio_dec':<10} {'top1_dec':<10} {'within%':<8} {'bytes':<7}"
    )
    print(hdr)
    for i, r in enumerate(rankings):
        print(
            f"{i:<5} {r['label']:<32} "
            f"{r.get('kld_decode_w', float('nan')):<11.4e} "
            f"{r.get('kld_jitter_decode_w', float('nan')):<11.4e} "
            f"{r.get('drift_ratio_decode_w', float('nan')):<10.2f} "
            f"{r.get('top1_agree_decode', float('nan')):<10.4f} "
            f"{r.get('frac_within_jitter_decode', float('nan')) * 100:<8.2f} "
            f"{str(r.get('total_bytes_per_token', '-')):<7}"
        )

    if args.out:
        args.out.write_text(json.dumps(rankings, indent=2))
        print(f"\nWrote rankings to {args.out}", flush=True)


if __name__ == "__main__":
    main()
