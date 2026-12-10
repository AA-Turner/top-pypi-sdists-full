#!/usr/bin/env python3
"Generate calibrated K and V centroids for a model."

import argparse
import inspect
from pathlib import Path

import torch

from tkv.calibration._centroid_fit import (
    _extract_kv,
    _fit_centroids_core,
    fit_centroids_from_captured_kv,
    quantize_mse,
)
from tkv.calibration._corpus import build_corpus_tokens
from tkv.calibration.q_profile import QProfile, capture_hf_query_profile
from tkv.config import tkv_flags

# Corpus loaders + tokenization live in `_corpus.py` (imported above) so the
# other calibration stages can reuse them without importing this module.
# `build_corpus_tokens` is re-exported via that import so tests can
# monkeypatch `calibrate_centroids.build_corpus_tokens` and `run_calibration`
# (which calls it as a module global) sees the patched version.
#
# The centroid-fit core (`quantize_mse`, `_extract_kv`,
# `fit_centroids_from_captured_kv`, `_fit_centroids_core`) lives in
# `_centroid_fit.py` and is re-exported here unchanged so callers keep
# importing these names from `calibrate_centroids`: `run_calibration` uses
# `_extract_kv` + `fit_centroids_from_captured_kv`; `improvement_pct` imports
# `quantize_mse`; the byte-identity test imports `fit_centroids_from_captured_kv`.

__all__ = [
    "get_kv_cache_layers",
    "get_num_kv_heads",
    "quantize_mse",
    "_extract_kv",
    "fit_centroids_from_captured_kv",
    "_fit_centroids_core",
    "_resolve_bit_widths",
    "build_corpus_tokens",
    "run_calibration",
    "calibrate_centroids",
    "main",
]

# --- Helpers ---------------------------------------------------------------


#: Per-layer ``layer_types`` values that carry a paged KV cache.
_KV_LAYER_KINDS = frozenset({"full_attention", "sliding_attention"})

#: ``layers_block_type`` / ``hybrid_override_pattern`` block names mapped onto
#: the ``layer_types`` vocabulary. Blocks absent from this map carry no KV.
_BLOCK_TYPE_TO_LAYER_TYPE = {"attention": "full_attention"}

#: ``hybrid_override_pattern`` symbols, per NemotronH's bundled
#: ``configuration_nemotron_h.py``. Mirrors
#: ``arbi_serve.models.nemotron_h.decode_hybrid_pattern`` — one grammar.
_HYBRID_PATTERN_BLOCKS = {"M": "mamba", "*": "attention", "-": "mlp"}


def decode_hybrid_pattern(pattern: str) -> list[str]:
    """Decode a NemotronH ``hybrid_override_pattern`` into a block-type list."""
    out: list[str] = []
    for ch in pattern:
        block = _HYBRID_PATTERN_BLOCKS.get(ch)
        if block is None:
            raise ValueError(
                f"decode_hybrid_pattern: unsupported symbol {ch!r} in "
                f"hybrid_override_pattern (expected "
                f"{' / '.join(sorted(_HYBRID_PATTERN_BLOCKS))})."
            )
        out.append(block)
    return out


def _layer_types_from_config(text_cfg: dict) -> list[str] | None:
    "Return the configured per-layer attention topology, if declared."
    layer_types = text_cfg.get("layer_types")
    if layer_types:
        return list(layer_types)
    blocks = text_cfg.get("layers_block_type")
    if not blocks:
        pattern = text_cfg.get("hybrid_override_pattern")
        if not pattern:
            return None
        blocks = decode_hybrid_pattern(pattern)
    return [_BLOCK_TYPE_TO_LAYER_TYPE.get(b, b) for b in blocks]


def get_kv_cache_layers(config) -> list[tuple[int, str]]:
    text_cfg = config.to_dict().get("text_config", config.to_dict())
    layer_types = _layer_types_from_config(text_cfg)
    if not layer_types:
        n = int(text_cfg.get("num_hidden_layers", 0))
        num_loops = max(1, int(text_cfg.get("num_loops") or 1))
        layer_types = ["full_attention"] * (n * num_loops)
    # Gemma-4 E2B-style KV sharing: the last num_kv_shared_layers reuse an
    # earlier owner layer's cache, own no KV of their own, and must not be
    # calibrated (they produce no captures and no runtime cache either).
    n_shared = int(text_cfg.get("num_kv_shared_layers") or 0)
    if n_shared:
        layer_types = layer_types[: len(layer_types) - n_shared]
    return [(i, t) for i, t in enumerate(layer_types) if t in _KV_LAYER_KINDS]


def get_num_kv_heads(config) -> int:
    text_cfg = config.to_dict().get("text_config", config.to_dict())
    return text_cfg.get("num_key_value_heads", 2)


def _resolve_bit_widths(args) -> list[int]:
    "Return the bit widths selected by the arguments."
    declared = {
        int(w)
        for w in (
            getattr(args, "k_bit_width", None) or args.bit_width,
            getattr(args, "v_bit_width", None) or args.bit_width,
        )
    }
    if not getattr(args, "multi_bits", False):
        return sorted(declared)
    raw_extra = getattr(args, "extra_bit_widths", None) or ""
    if isinstance(raw_extra, str) and raw_extra.strip().lower() == "extended":
        return sorted(declared | {2, 3, 4, 5, 6, 7, 8})
    if isinstance(raw_extra, str) and raw_extra.strip():
        try:
            widths = {int(b) for b in raw_extra.split(",")}
        except ValueError as err:
            raise SystemExit(
                f"--extended-bit-widths expects 'extended' or "
                f"comma-separated ints; got {raw_extra!r}"
            ) from err
        bad = sorted(b for b in widths if b < 2 or b > 8)
        if bad:
            raise SystemExit(
                f"--extended-bit-widths values must be in [2, 8]; got bad entries {bad}"
            )
        return sorted(declared | widths)
    return sorted(declared | {2, 4, 8})


# --- Main ------------------------------------------------------------------


def _refuse_incomplete_capture(
    kv_layers: list[tuple[int, str]],
    captured_k: dict[int, list],
    captured_v: dict[int, list],
) -> None:
    "Raise if any KV-bearing layer lacks K or V captures."
    claimed = [i for i, _ in kv_layers]
    missing_k = [i for i in claimed if not captured_k.get(i)]
    missing_v = [i for i in claimed if not captured_v.get(i)]
    missing = sorted(set(missing_k) | set(missing_v))
    if not missing:
        return
    got = [i for i in claimed if i not in set(missing)]
    raise SystemExit(
        f"[calibrate_centroids] captured KV for {len(got)}/{len(claimed)} "
        f"KV-bearing layers; {len(missing)} produced nothing: {missing}.\n"
        f"Claimed KV layers (from the config's layer topology): {claimed}\n"
        f"Captured layer ids (from past_key_values): {sorted(captured_k)}\n"
        f"A bundle fitted from this would be missing those layers entirely — "
        f"an empty or partial artifact that loads and silently serves default "
        f"centroids. Two known causes: the config's topology spelling is not "
        f"one of layer_types / layers_block_type / hybrid_override_pattern, so "
        f"non-attention layers were claimed as KV-bearing; or the cache indexes "
        f"attention layers compactly (0..N-1) while the topology names model "
        f"layer indices, so the two never line up."
    )


def run_calibration(
    args,
    model,
    tokenizer,
    config,
    kv_layers: list[tuple[int, str]],
    num_kv_heads: int,
) -> dict:
    "Capture per-layer K/V activations and fit their centroids."
    print(f"\n{'=' * 70}")
    print(f"Calibration pass: runs={args.num_runs}")
    print(f"Corpora: {','.join(args.corpora)}, tokens/run: {args.num_tokens}")
    print(f"{'=' * 70}\n")

    # Tail-coverage floor for K=8 multi-bits. At K=8 the outermost Lloyd
    # centroids each own a thin tail quantile of the scalar distribution, so
    # the sample count backing them scales with the pooled token count rather
    # than with the bulk of the distribution the H_kv * D_pad fan-out already
    # oversamples: the floor has to be set by what the TAIL sees, not by what
    # the fit as a whole sees. ``prompt_basket.MIN_UNIQUE_TOKENS`` is that
    # floor. Below it the tail centroids are fit from a handful of outlier
    # scalars each and overfit, which ``improvement_pct`` reports as Lloyd
    # scoring worse than the analytic Gaussian codebook. Demanding more tokens
    # than strictly necessary only costs capture time, so raise hard and let
    # the symptom surface at calibration time rather than in eval.
    K8_TOKEN_FLOOR = int(
        getattr(args, "min_unique_tokens", None) or tkv_flags().calib_min_unique_tokens
    )
    needs_k8 = (
        getattr(args, "multi_bits", False)
        or int(getattr(args, "k_bit_width", 0) or args.bit_width) >= 8
        or int(getattr(args, "v_bit_width", 0) or args.bit_width) >= 8
    )
    # Lloyd fits on tokens POOLED across all runs (see `pooled = torch.cat(...)`
    # below), so the tail-coverage floor is a function of the POOLED total
    # (num_tokens * num_runs), not the per-run count. Checking the pooled
    # total lets large models split the budget across several smaller forwards
    # (identical Lloyd statistics) instead of one long forward whose
    # linear-attn layer can OOM.
    pooled_tokens = int(args.num_tokens) * max(1, int(getattr(args, "num_runs", 1)))
    if needs_k8 and pooled_tokens < K8_TOKEN_FLOOR:
        if not getattr(args, "allow_undersampled_k8", False):
            raise SystemExit(
                f"[calibrate_centroids] pooled tokens={pooled_tokens} "
                f"(num_tokens={args.num_tokens} * num_runs={getattr(args, 'num_runs', 1)}) "
                f"is below the K=8 tail-coverage floor ({K8_TOKEN_FLOOR}). "
                f"At K=8 (256 centroids), the outermost bins each see "
                f"~0.4% of samples; with fewer than {K8_TOKEN_FLOOR} "
                f"POOLED tokens the tail centroids get <8 samples each and "
                f"Lloyd overfits (improvement_pct can flip NEGATIVE vs "
                f"analytic Gaussian). Raise --num-tokens or --num-runs so "
                f"their product >= {K8_TOKEN_FLOOR}, or pass "
                f"--allow-undersampled-k8 to opt in to the known-broken "
                f"regime (do NOT use for production)."
            )
        print(
            f"[calibrate_centroids] WARNING: --num-tokens={args.num_tokens} "
            f"is below the K=8 tail-coverage floor ({K8_TOKEN_FLOOR}); "
            f"--allow-undersampled-k8 set, proceeding. K=8 tail centroids "
            f"will be undersampled — bundle is for diagnostic use only.\n",
            flush=True,
        )

    # Per-layer per-run RAW captured activations in the (S, H_kv, D) layout
    # the centroid-fit core consumes. This loop only EXTRACTS K/V (and Fisher
    # weights when weighted); all scale/normalise/rotate/Lloyd/bundle work is
    # delegated to fit_centroids_from_captured_kv so there is exactly one
    # centroid-fit implementation. K is post-k_norm + post-RoPE; V is raw
    # post-v_proj (the deployed KV representation; see core docstring).
    captured_k: dict[int, list[torch.Tensor]] = {i: [] for i, _ in kv_layers}
    captured_v: dict[int, list[torch.Tensor]] = {i: [] for i, _ in kv_layers}
    # Weighted mode (Fisher-gradient): per-position-per-head sample weights,
    # separate for K and V since their downstream role differs. Each entry is
    # shape (S, H_kv).
    captured_wk: dict[int, list[torch.Tensor]] = {i: [] for i, _ in kv_layers}
    captured_wv: dict[int, list[torch.Tensor]] = {i: [] for i, _ in kv_layers}
    # Q's per-channel profile, post-RoPE like K: the K-side scale exponent is
    # derived from it (tkv/calibration/q_profile.py).
    q_profile = QProfile()
    kv_ids = [i for i, _ in kv_layers]

    # With device_map="auto", args.device is "cpu" but the embedding layer
    # lives on a GPU. Route input_ids to whichever device the embedding is on.
    try:
        input_device = next(model.get_input_embeddings().parameters()).device
    except Exception:
        input_device = args.device

    # In the non-weighted path we only consume outputs.past_key_values; the
    # full lm_head logits tensor (S × vocab) is never read.
    # Tell HF to materialise logits for a single position so the giant
    # matmul + activation are skipped. HF renamed the kwarg num_logits_to_keep
    # → logits_to_keep across versions; pick whichever this model's forward
    # accepts. past_key_values is identical either way.
    logits_keep_kwarg: str | None = None
    if not args.weighted:
        try:
            fwd_params = inspect.signature(model.forward).parameters
        except (TypeError, ValueError):
            fwd_params = {}
        if "logits_to_keep" in fwd_params:
            logits_keep_kwarg = "logits_to_keep"
        elif "num_logits_to_keep" in fwd_params:
            logits_keep_kwarg = "num_logits_to_keep"
    for run_idx in range(args.num_runs):
        input_ids = build_corpus_tokens(
            tokenizer,
            corpora=args.corpora,
            n_tokens_total=args.num_tokens,
            seed=run_idx,
        ).to(input_device)

        # Truncate to the model's max length to avoid HF errors on long inputs
        max_pos = getattr(getattr(model, "config", None), "max_position_embeddings", 8192)
        if input_ids.shape[1] > max_pos:
            input_ids = input_ids[:, :max_pos]

        print(
            f"Run {run_idx + 1}/{args.num_runs}: forward pass with {input_ids.shape[1]} tokens..."
        )
        fwd_kwargs = dict(use_cache=True)

        # Fisher-weighted mode: hook each layer's k_proj and v_proj outputs
        # so we can compute per-position-per-head gradients of the LM loss
        # after backward(). The gradient directly measures "how much does a KV
        # perturbation at this position change the output distribution", i.e.
        # Fisher info.
        hook_k_outs: dict[int, torch.Tensor] = {}
        hook_v_outs: dict[int, torch.Tensor] = {}
        hook_handles: list = []
        if args.weighted:
            # Map our kv_layers indices to the matching self_attn modules.
            def _find_self_attn_modules():
                out = {}
                for name, mod in model.named_modules():
                    if "self_attn" not in name:
                        continue
                    parts = name.split(".")
                    for i, p in enumerate(parts):
                        if p == "layers" and i + 1 < len(parts) and parts[i + 1].isdigit():
                            idx = int(parts[i + 1])
                            if hasattr(mod, "k_proj") and hasattr(mod, "v_proj"):
                                out[idx] = mod
                            break
                return out

            attn_mods = _find_self_attn_modules()
            n_phys = len(attn_mods)
            k_calls: dict[int, int] = {}
            v_calls: dict[int, int] = {}

            def _mk_hook(store, calls, phys_idx, stride):
                def _hook(module, inp, out):
                    out.requires_grad_(True)
                    out.retain_grad()
                    loop_idx = calls.get(phys_idx, 0)
                    calls[phys_idx] = loop_idx + 1
                    store[loop_idx * stride + phys_idx] = out
                    return out

                return _hook

            for phys_idx, mod in sorted(attn_mods.items()):
                hook_handles.append(
                    mod.k_proj.register_forward_hook(
                        _mk_hook(hook_k_outs, k_calls, phys_idx, n_phys)
                    )
                )
                hook_handles.append(
                    mod.v_proj.register_forward_hook(
                        _mk_hook(hook_v_outs, v_calls, phys_idx, n_phys)
                    )
                )
            # Need gradient path for Fisher — labels trigger HF CE loss.
            fwd_kwargs["labels"] = input_ids

        if args.weighted:
            # Gradient-enabled path: forward + backward for Fisher.
            with capture_hf_query_profile(model, kv_ids, q_profile):
                outputs = model(input_ids, **fwd_kwargs)
            loss = outputs.loss
            print(f"  (Fisher) LM loss = {loss.item():.4f}", flush=True)
            loss.backward()
            key_cache, value_cache = _extract_kv(outputs.past_key_values)
        else:
            # Suppress the unused lm_head logits — see logits_keep_kwarg above.
            if logits_keep_kwarg is not None:
                fwd_kwargs[logits_keep_kwarg] = 1
            with torch.inference_mode(), capture_hf_query_profile(model, kv_ids, q_profile):
                outputs = model(input_ids, **fwd_kwargs)
                key_cache, value_cache = _extract_kv(outputs.past_key_values)

        # Release hooks immediately so they don't fire on any downstream
        # ops (e.g. the L2-sum below).
        for h in hook_handles:
            h.remove()

        for layer_idx, _ in kv_layers:
            if layer_idx not in key_cache:
                continue
            k_raw = key_cache[layer_idx]
            # Keep the model's native dtype (bf16/fp16) instead of upcasting
            # to fp32 here: half->fp32 is an *exact, lossless* widening, so
            # deferring the upcast to the centroid-fit core yields byte-
            # identical fp32 inputs while halving the stored-pool size and the
            # CPU<->GPU transfer at capture. Layout is the contract the core
            # expects: (S, H_kv, D), K = post-k_norm + post-RoPE.
            k = k_raw.detach().squeeze(0).permute(1, 0, 2).contiguous().cpu()
            # k shape: (S, H_kv, D)
            S, H_kv = k.shape[0], k.shape[1]
            captured_k[layer_idx].append(k)

            # Fisher weights: per-position-per-head gradient magnitude from
            # the k_proj hook. hook_k_outs[layer_idx] shape: (B, S, H_kv*D_head).
            # Reshape to (B, S, H_kv, D_head), take Σ over D_head of grad²,
            # drop B dim (B=1 in calibration).
            if args.weighted and layer_idx in hook_k_outs:
                k_hook_out = hook_k_outs[layer_idx]
                if k_hook_out.grad is not None:
                    g = k_hook_out.grad.detach().float()
                    # (B, S, H_kv*D_head) → (B, S, H_kv, D_head) → (S, H_kv)
                    g = g.view(g.shape[0], g.shape[1], H_kv, -1).pow(2).sum(dim=-1)
                    fisher_k = g.squeeze(0).cpu()  # (S, H_kv)
                    assert fisher_k.shape[0] == S, f"fisher_k S={fisher_k.shape[0]} vs key S={S}"
                    captured_wk[layer_idx].append(fisher_k.contiguous())
                else:
                    print(f"  WARN: layer {layer_idx} k-hook has no grad", flush=True)

            v_raw = value_cache.get(layer_idx)
            if v_raw is not None:
                # Keep native half dtype (see K-side note above) — exact upcast.
                # V = raw post-v_proj (no norm, no RoPE).
                v = v_raw.detach().squeeze(0).permute(1, 0, 2).contiguous().cpu()
                captured_v[layer_idx].append(v)

                # V-side Fisher (mirrors K-side above).
                if args.weighted and layer_idx in hook_v_outs:
                    v_hook_out = hook_v_outs[layer_idx]
                    if v_hook_out.grad is not None:
                        g = v_hook_out.grad.detach().float()
                        g = g.view(g.shape[0], g.shape[1], H_kv, -1).pow(2).sum(dim=-1)
                        fisher_v = g.squeeze(0).cpu()  # (S, H_kv)
                        assert fisher_v.shape[0] == S, (
                            f"fisher_v S={fisher_v.shape[0]} vs key S={S}"
                        )
                        captured_wv[layer_idx].append(fisher_v.contiguous())
                    else:
                        print(f"  WARN: layer {layer_idx} v-hook has no grad", flush=True)

        # Free the KV cache + Fisher-hook tensors before next run. Hook
        # tensors hold grads and, without explicit clearing here, accumulate
        # across runs until they OOM. `del outputs` drops the
        # forward outputs incl. past_key_values; the per-layer k/v_raw views
        # we keep have already been .cpu()-copied out of the GPU cache.
        del outputs, key_cache, value_cache
        if args.weighted:
            del loss
            hook_k_outs.clear()
            hook_v_outs.clear()
            model.zero_grad(set_to_none=True)
        # Empty the CUDA allocator cache whenever a GPU is in play — under
        # device_map="auto" args.device is "cpu" but the model + KV cache
        # live on GPU, so gating on args.device would leak fragmentation
        # across runs.
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    _refuse_incomplete_capture(kv_layers, captured_k, captured_v)

    # The whole scale -> norm+rotate -> Lloyd -> store pipeline is delegated to
    # the single shared centroid-fit core. run_calibration owns ONLY extraction.
    return fit_centroids_from_captured_kv(
        captured_k,
        captured_v,
        kv_layers=kv_layers,
        num_kv_heads=num_kv_heads,
        model_name=args.model,
        bit_widths=_resolve_bit_widths(args),
        diagnostics=bool(getattr(args, "diagnostics", False)),
        weighted=bool(args.weighted),
        captured_wk=captured_wk,
        captured_wv=captured_wv,
        captured_q_sqsum=q_profile.sqsum,
        corpora=args.corpora,
        num_runs=args.num_runs,
        tokens_per_run=args.num_tokens,
    )


def _build_arg_parser() -> argparse.ArgumentParser:
    """Build the CLI parser. Shared with the orchestrator to keep flag set
    in one place.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="Qwen/Qwen3.5-0.8B")
    parser.add_argument(
        "--bit-width",
        type=int,
        default=4,
        choices=[2, 3, 4, 5, 6, 7, 8],
        help="Shared K/V bit width for single-width calibration "
        "(opt-out of default multi-bits via --no-multi-bits). "
        "Overridden per-side by --k-bit-width / --v-bit-width.",
    )
    parser.add_argument(
        "--k-bit-width",
        type=int,
        default=None,
        choices=[2, 3, 4, 5, 6, 7, 8],
        help="K-side bit width. Defaults to --bit-width.",
    )
    parser.add_argument(
        "--v-bit-width",
        type=int,
        default=None,
        choices=[2, 3, 4, 5, 6, 7, 8],
        help="V-side bit width. Defaults to --bit-width.",
    )
    parser.add_argument(
        "--extra-bit-widths",
        default=None,
        help="When --multi-bits is on, override the default bit-width "
        "set {2, 4, 8}. Pass 'extended' for {2, 3, 4, 5, 6, 7, 8} or "
        "a comma-separated list (e.g. '2,4,6,8'). Each value must "
        "satisfy 2 <= bw <= 8.",
    )
    # Multi-bits is the DEFAULT: produce centroids at {2,4,8} bits for
    # both K and V so downstream users can pick bit-widths without re-calibrating.
    # Use --no-multi-bits to fall back to single-width (faster, --bit-width applies).
    parser.add_argument(
        "--multi-bits",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Bundle mode (default ON): fit Lloyd at bits {2,4,8} "
        "for both K and V on the same pooled activations. "
        "One model forward, six Lloyd fits per layer. Produces "
        "a calibration file with per-(layer, side, "
        "bit_width) centroids; smart-mix allocations are calibrated "
        "on it afterwards. "
        "Use --no-multi-bits for single-width calibration "
        "(faster, uses --bit-width).",
    )
    parser.add_argument(
        "--num-tokens",
        type=int,
        default=4096,
        help=(
            "Total tokens per run, split across corpora. Default 4096 is "
            "sized for K=4 (16 centroids); for K=8 (256 centroids) the "
            "TAIL centroids cover ~0.4%% quantile slices each, so target "
            ">= TKV_CALIB_MIN_UNIQUE_TOKENS pooled (8x scale-up tracks the 16x centroid "
            "count, with the per-token rotated-scalar fan-out of "
            "H_kv*D_pad keeping per-centroid sample budget comfortable "
            "in the bulk). Under-sampling at K=8 leaves the outermost "
            "centroids placed from a handful of outlier samples, which "
            "accumulates quantization drift over long decode chains. "
            "Calibrating multi-bits or K>=8 below that floor "
            "is a HARD error; pass --allow-undersampled-k8 to opt in "
            "(diagnostic only)."
        ),
    )
    parser.add_argument(
        "--allow-undersampled-k8",
        action="store_true",
        help="Disable the K=8 pooled-token floor. Lloyd tail "
        "centroids will be fit on <8 samples each and likely overfit; "
        "the resulting bundle silently degrades long-decode accuracy. "
        "Diagnostic / ablation only — never for production.",
    )
    parser.add_argument(
        "--min-unique-tokens",
        dest="min_unique_tokens",
        type=int,
        default=tkv_flags().calib_min_unique_tokens,
        help="Pooled-token floor for K=8 tail coverage (default TKV_CALIB_MIN_UNIQUE_TOKENS).",
    )
    parser.add_argument(
        "--num-runs",
        type=int,
        default=3,
        help="Number of forward passes; each samples a different corpus segment",
    )
    parser.add_argument(
        "--corpora",
        default="c4",
        help="Comma-separated subset of: c4,wikitext,gsm8k,code. "
        "Default: c4 only (GPTQ/AWQ convention). Task-mix "
        "(gsm8k/code) is discouraged below ~7B per "
        "Williams & Aletras 2024 (arXiv:2405.20835); "
        "wikitext is a control only (eval uses wikitext test).",
    )
    parser.add_argument("--device", default="cpu")
    parser.add_argument(
        "--device-map",
        default=None,
        help="HF device_map override. Use 'auto' to let accelerate "
        "split the model across multiple GPUs (and spill to CPU "
        "if needed) — required for 27B+ on 24 GB GPUs. When set, "
        "--device is ignored.",
    )
    parser.add_argument(
        "--offload-folder",
        default=None,
        help="Disk-offload folder for tensors that don't fit in GPU+CPU "
        "RAM. Only used with --device-map=auto on very large models.",
    )
    parser.add_argument(
        "--max-memory-per-gpu",
        default=None,
        help="Cap weight placement per GPU (e.g. '18GiB') to leave "
        "headroom for activations during forward pass. Required "
        "for 27B+ hybrid models (linear-attn fp32 cast blows up "
        "at ~24 GB). Only used with --device-map=auto.",
    )
    parser.add_argument(
        "--cpu-max-memory",
        default=None,
        help="Max RAM for CPU spill under --device-map=auto. When set, a "
        "'cpu' bucket is added to max_memory so accelerate may spill "
        "weights to host RAM. Leave UNSET (default) together with a high "
        "--max-memory-per-gpu to keep all weights GPU-resident and avoid "
        "the per-step CPU<->GPU shuffle. (e.g. '120GiB')",
    )
    parser.add_argument(
        "--diagnostics",
        action="store_true",
        help="Compute report-only diagnostics that do NOT affect the served "
        "centroids: the Gaussian-vs-pooled Improv%% table and per-run Lloyd "
        "fits (cross-run centroid std). Off by default — these add multiple "
        "extra Lloyd fits + quantize_mse passes per (layer, bit-width) and "
        "dominate large-model calibration wall-clock.",
    )
    parser.add_argument("--output", default=None, help="Output JSON path")
    return parser


def calibrate_centroids(args: argparse.Namespace) -> tuple[Path, dict]:
    "Fit per-layer K/V centroids and merge them into the calibration store."
    # Fisher-weighted Lloyd is disabled: at matched byte budget it is
    # dominated by MSE-Lloyd plus the drift-greedy per-layer allocation in
    # tkv.calibration.bit_allocation_solver.
    args.weighted = False

    if isinstance(args.corpora, str):
        args.corpora = [c.strip() for c in args.corpora.split(",") if c.strip()]

    from transformers import AutoConfig, AutoModelForCausalLM, AutoTokenizer

    config = AutoConfig.from_pretrained(args.model, trust_remote_code=True)
    kv_layers = get_kv_cache_layers(config)
    num_kv_heads = get_num_kv_heads(config)

    print(f"Model: {args.model}")
    print(f"KV-bearing layers: {len(kv_layers)} total")
    print(f"num_kv_heads={num_kv_heads}  bit_width=TQ{args.bit_width}")
    print(f"Corpora: {args.corpora}  num_runs: {args.num_runs}")

    print("\nLoading model...")
    tokenizer = AutoTokenizer.from_pretrained(args.model, trust_remote_code=True)
    # If the checkpoint carries a quantization_config (AWQ / GPTQ / FP8 /
    # compressed-tensors), HF needs to take its quant-aware path and we
    # must NOT force dtype=bfloat16 — that silently marks the quant
    # tensors as "missing" and inits fresh empties, which OOMs on a large
    # model.
    is_quantized = getattr(config, "quantization_config", None) is not None
    # device_map selection:
    #   - --device-map=auto → multi-GPU + CPU spill via accelerate, for a
    #     model that does not fit on one device
    #   - otherwise → single device (CPU by default, override with --device=cuda)
    effective_device_map = args.device_map if args.device_map else args.device
    # Use SDPA attention: faster than eager and numerically equivalent for the
    # KV-cache we capture (we hook k_proj/v_proj outputs and read
    # past_key_values; the attention kernel doesn't alter what we store).
    load_kwargs = dict(
        device_map=effective_device_map,
        trust_remote_code=True,
        attn_implementation="sdpa",
    )
    if args.offload_folder:
        load_kwargs["offload_folder"] = args.offload_folder
    if args.max_memory_per_gpu and effective_device_map == "auto":
        n_gpu = torch.cuda.device_count()
        max_mem = {i: args.max_memory_per_gpu for i in range(n_gpu)}
        # Only offer a CPU spill bucket when the caller explicitly asks for
        # one. With it unset, accelerate keeps every weight on GPU (given a
        # high --max-memory-per-gpu), avoiding the per-forward CPU<->GPU
        # weight shuffle that throttles calibration.
        if args.cpu_max_memory:
            max_mem["cpu"] = args.cpu_max_memory
        load_kwargs["max_memory"] = max_mem
        print(f"  max_memory: {max_mem}")
    if not is_quantized:
        load_kwargs["dtype"] = torch.bfloat16
    else:
        qmethod = (
            getattr(config.quantization_config, "quant_method", "unknown")
            if not isinstance(config.quantization_config, dict)
            else config.quantization_config.get("quant_method", "unknown")
        )
        print(f"  detected quantization: {qmethod} — letting HF handle dtype")
    print(f"  device_map: {effective_device_map}")
    model = AutoModelForCausalLM.from_pretrained(args.model, **load_kwargs)
    model.eval()

    fit = run_calibration(args, model, tokenizer, config, kv_layers, num_kv_heads)

    from tkv.runtime.calibration_store import merge_store, update_store

    if args.output is None:
        model_short = args.model.replace("/", "_").lower()
        out_path = Path(f"calibrations/{model_short}.json")
    else:
        out_path = Path(args.output)
    store = update_store(str(out_path), fit["model"], lambda st: merge_store(st, fit))
    print(f"\nMerged into {out_path} (entries {sorted(store['calibrations'])})")

    del model
    if args.device != "cpu":
        torch.cuda.empty_cache()

    return out_path, store


def main():
    """CLI entry point: parse args, run Stage 1, merge into the store."""
    args = _build_arg_parser().parse_args()
    calibrate_centroids(args)


if __name__ == "__main__":
    main()
