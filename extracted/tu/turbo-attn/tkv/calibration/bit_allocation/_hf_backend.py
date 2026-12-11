# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"HuggingFace calibration backend using tkv-served attention."

from __future__ import annotations

import hashlib
import json
import os
import threading
import time
from collections.abc import Mapping
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from tkv.calibration.backend import (
    Allocation,
    PromptScore,
    ScoreResult,
    ScoringSpec,
    allocation_store,
    position_score,
)

#: The name this backend registers its attention function under in
#: transformers' ``AttentionInterface``.
ATTN_IMPLEMENTATION = "tkv_calibration"

#: Install hint, the one message a missing extra produces.
EXTRA_HINT = (
    "the 'hf' calibration backend needs transformers, an optional extra: "
    "pip install 'turbo-attn[calibrate-hf]'. It is the engine-agnostic fallback; "
    "arbi-serve's own 'arbiserve' backend does not need it."
)

# _UNFOLDED_OUTPUT_ROTATION: the V-side output rotation runs per step
# (``rotate_output``) rather than folded into o_proj's weight. The fold refuses
# gated attention (Qwen3.5's sigmoid gate sits between attention and o_proj),
# and the served engines run these models unfolded too, so leaving every Core
# at ``_o_proj_folded = False`` is the served numerics, not an approximation.

# _HF_CACHE_HOLDS_SERVED_KV: transformers' cache also appends bf16 K/V on the
# served layers. It is kept because the same object carries the recurrent
# state of linear-attention layers across chunks; the served layers read only
# the chunk's new K/V from it and attend over tkv's paged cache.


#: ``id(attention module) -> the backend serving it``. transformers' attention
#: registry is process-global, so one dispatcher is registered and each call
#: is routed to the backend that owns the calling module: several backends
#: (one per worker thread) can share a process.
_OWNER: dict[int, Any] = {}

#: Serialises declaring an allocation. ``TKV_BITS`` / ``TKV_CALIBRATION_FILE``
#: / ``TKV_CALIBRATION_BASIS`` are process environment, read back by the load
#: path; two backends declaring at once would each read the other's store.
_DECLARE_LOCK = threading.Lock()


def _dispatch(module, query, key, value, attention_mask, scaling=None, **kw):
    owner = _OWNER.get(id(module))
    if owner is None:
        # A module outside every served decoder (a vision tower) never runs on
        # a text spec; if one does, it gets transformers' own kernel.
        fn = _transformers().AttentionInterface()["sdpa"]
        return fn(module, query, key, value, attention_mask, scaling=scaling, **kw)
    return owner._attention(module, query, key, value, attention_mask, scaling=scaling, **kw)


def _transformers():
    try:
        import transformers
    except ImportError as e:
        raise RuntimeError(EXTRA_HINT) from e
    return transformers


def step_metadata(
    *, start: int, n: int, page_size: int, block_table, pool, device
) -> SimpleNamespace:
    "Build per-step attention metadata for one sequence."
    import torch

    from tkv.runtime.page_metadata import (
        compute_bypass_safe,
        decorate_metadata_for_tkv,
    )

    seq = int(start) + int(n)
    qsl_cpu = torch.tensor([0, int(n)], dtype=torch.int32)
    sl_cpu = torch.tensor([seq], dtype=torch.int32)
    meta = SimpleNamespace(
        slot_mapping=torch.arange(int(start), seq, dtype=torch.int64, device=device),
        query_start_loc=qsl_cpu.to(device),
        seq_lens=sl_cpu.to(device),
        max_query_len=int(n),
        max_seq_len=seq,
        block_table=block_table,
        causal=True,
        sliding_window=None,
        num_actual_tokens=int(n),
    )
    meta._tq_bypass_safe = compute_bypass_safe(
        query_start_loc_cpu=qsl_cpu, seq_lens_cpu=sl_cpu, num_reqs=1
    )
    decorate_metadata_for_tkv(
        meta,
        pool=pool,
        seq_lens=meta.seq_lens,
        block_table=block_table,
        num_seqs=1,
        num_actual_tokens=int(n),
        max_blk=int(block_table.shape[1]),
        engine_is_cuda_standalone=True,
    )
    return meta


def layout_offsets(ops, num_kv_heads: int) -> tuple:
    "Return codec storage offsets and packed dimensions."
    from tkv.kernels.cuda_compress_store import fused_cs_layout

    k_pd, v_pd = ops.k_packed_dim, ops.v_packed_dim
    lay = fused_cs_layout(int(num_kv_heads), k_pd, v_pd, page_size=1)
    return (
        lay["k_packed_off"],
        lay["k_norm_off"],
        lay["v_packed_off"],
        lay["v_norm_off"],
        k_pd,
        v_pd,
    )


class HFCalibrationBackend:
    """A HuggingFace causal LM, loaded once, serving allocation after allocation."""

    name = "hf in-process (tkv served attention)"

    def __init__(
        self,
        *,
        model: str,
        store: dict,
        basis: str,
        workdir: str,
        prefill_chunk: int,
        device: int | str = 0,
        max_model_len: int = 16384,
        page_size: int = 128,
        dtype: str = "bfloat16",
    ):
        import torch

        tf = _transformers()
        self.store, self.basis, self.workdir = store, str(basis), Path(workdir)
        (self.workdir / "allocations").mkdir(parents=True, exist_ok=True)
        self.chunk, self.page_size = int(prefill_chunk), int(page_size)
        self.device = torch.device(f"cuda:{device}" if isinstance(device, int) else device)
        if self.device.type == "cuda":
            if self.device.index is None:
                self.device = torch.device("cuda", torch.cuda.current_device())
            torch.cuda.set_device(self.device)
        self.num_pages = -(-int(max_model_len) // self.page_size)
        self.max_model_len = self.num_pages * self.page_size

        t0 = time.perf_counter()
        # Split-K decode is autotuned per batch size up to the deployment's
        # max concurrency, as a serving engine declares from its max batch;
        # this backend decodes one sequence.
        os.environ.setdefault("TKV_AUTOTUNE_MAX_BATCH", "1")
        tf.AttentionInterface.register(ATTN_IMPLEMENTATION, _dispatch)
        self.model = tf.AutoModelForCausalLM.from_pretrained(
            model,
            dtype=getattr(torch, dtype),
            attn_implementation=ATTN_IMPLEMENTATION,
            device_map={"": self.device},
        ).eval()
        self.load_seconds = time.perf_counter() - t0
        self._served = self._served_modules()
        any_mod = next(iter(self._served.values()))
        self.head_dim = int(any_mod.head_dim)
        cfg = self.model.config.get_text_config()
        self.num_heads = int(cfg.num_attention_heads)
        self.num_kv_heads = int(cfg.num_key_value_heads)
        for key, have in (("head_dim", self.head_dim), ("num_kv_heads", self.num_kv_heads)):
            if int(store["model"][key]) != have:
                raise ValueError(
                    f"the store says {key}={store['model'][key]}, the model has {have}"
                )

        from tkv.core import padded_dim
        from tkv.runtime.page_metadata import TQBufferPool

        self.d_pad = padded_dim(self.head_dim)
        self._block_table = torch.arange(
            self.num_pages, dtype=torch.int32, device=self.device
        ).unsqueeze(0)
        self._pool = TQBufferPool(
            block_size=self.page_size,
            num_q_heads=1,
            head_size=self.head_dim,
            d_pad=self.d_pad,
            device=self.device,
            max_num_seqs=1,
            max_blk=self.num_pages,
            max_num_tokens=max(self.chunk, 1),
            max_prefill_num_seqs=1,
            max_prefill_max_pages=self.num_pages,
        )
        self._cores: dict[tuple, Any] = {}  # (lid, k, v) or (lid, "bypass") -> core
        self._kv: dict[str, Any] = {}  # lid -> paged cache of the live layer
        self._active: dict[str, Any] = {}  # lid -> core
        self._meta: SimpleNamespace | None = None
        self.live: Allocation | None = None
        self._applied = False
        #: ``{lid: ([K], [V])}`` while :meth:`capture_kv` runs, else ``None``.
        self._capture: dict[str, tuple[list, list]] | None = None
        #: ``{lid: [Q]}`` while :meth:`capture_qkv` runs, else ``None``.
        self._capture_q: dict[str, list] | None = None

    # ── model plumbing ─────────────────────────────────────────────────────

    def _served_modules(self) -> dict[str, Any]:
        "Return attention modules for served layers, rejecting unsupported attention layers."
        from tkv.bundle.schema import served_layers
        from tkv.calibration._model_layout import decoder_layers

        served = set(served_layers(self.store))
        out, extra = {}, []
        for i, layer in enumerate(decoder_layers(self.model)):
            mod = getattr(layer, "self_attn", None)
            if mod is None:
                continue
            if str(i) in served:
                out[str(i)] = mod
            else:
                extra.append(i)
        missing = sorted(served - set(out), key=int)
        if extra or missing:
            raise ValueError(
                f"the file serves layers {sorted(served, key=int)}; the model's attention "
                f"layers not in it: {extra}; file layers with no attention module: {missing}"
            )
        self._lid_of = {id(m): lid for lid, m in out.items()}
        for m in out.values():
            _OWNER[id(m)] = self
        return out

    def _attention(self, module, query, key, value, attention_mask, scaling=None, **kw):
        "Route a Transformers attention call through the active tkv layer."
        import torch

        lid = self._lid_of[id(module)]
        meta = self._meta
        n = int(query.shape[2])
        if query.shape[0] != 1 or n != meta.num_actual_tokens or key.shape[2] != meta.max_seq_len:
            raise RuntimeError(
                f"layer {lid}: step shape (batch {query.shape[0]}, q {n}, kv {key.shape[2]}) "
                f"is not the step the metadata describes (q {meta.num_actual_tokens}, kv "
                f"{meta.max_seq_len}); the model and the paged cache have diverged"
            )
        core = self._active[lid]
        q = query[0].transpose(0, 1).contiguous()
        k = key[0, :, -n:].transpose(0, 1).contiguous()
        v = value[0, :, -n:].transpose(0, 1).contiguous()
        if getattr(self, "_capture", None) is not None:
            ks, vs = self._capture[lid]
            ks.append(k.detach().to("cpu"))
            vs.append(v.detach().to("cpu"))
        if getattr(self, "_capture_q", None) is not None:
            self._capture_q[lid].append(q.detach().to("cpu"))
        out = torch.empty_like(q)
        kv = self._kv[lid]
        core.compress_store(k, v, kv, meta.slot_mapping, emit_rotated=core.emit_rotated_for(meta))
        core.attend_step(
            query=q,
            key=k,
            value=v,
            kv_cache=kv,
            attn_metadata=meta,
            output=out,
            num_actual_tokens=n,
        )
        return out.unsqueeze(0), None

    def _impl(self, lid: str) -> SimpleNamespace:
        "Build the per-layer interface used by attention kernels."
        return SimpleNamespace(
            _layer_name=f"hf.layers.{lid}.self_attn",
            _layer_idx=int(lid),
            alibi_slopes=None,
            logits_soft_cap=0.0,
        )

    def _cache_for(self, lid: str, shape: tuple, dtype) -> Any:
        import torch

        kv = self._kv.get(lid)
        if kv is None or tuple(kv.shape) != shape or kv.dtype != dtype:
            self._kv.pop(lid, None)
            kv = torch.zeros(shape, dtype=dtype, device=self.device)
            self._kv[lid] = kv
        return kv

    # ── serving an allocation ──────────────────────────────────────────────

    def _bypass_core(self, lid: str):
        key = (lid, "bypass")
        if key not in self._cores:
            from tkv.runtime.bypass_core import build_bf16_bypass_core

            self._cores[key] = build_bf16_bypass_core(
                num_heads=self.num_heads,
                num_kv_heads=self.num_kv_heads,
                head_dim=self.head_dim,
                scale=float(self._served[lid].scaling),
                page_size=self.page_size,
            )
        return self._cores[key]

    def _codec_core(self, served, lid: str, k: int, v: int):
        "Build or retrieve the served core for a layer and width pair."
        key = (lid, int(k), int(v))
        if key in self._cores:
            return self._cores[key]
        from tkv import TkvCodec
        from tkv.config import tkv_flags
        from tkv.runtime.calibration import apply_calibration_to_ops
        from tkv.runtime.core_factory import build_tkv_core

        ops = TkvCodec(
            head_dim=self.head_dim,
            bit_width=int(k),
            v_bit_width=int(v) if int(v) != int(k) else None,
            device="cpu",
            k_norm_correction=tkv_flags().k_nc,
        )
        status = apply_calibration_to_ops(
            served, int(lid), ops, k_bw=int(k), v_bw=int(v), head_size=self.head_dim
        )
        if status != "applied":
            raise RuntimeError(
                f"layer {lid} K{k}V{v}: calibration {status!r}, refusing to serve it"
            )
        core = build_tkv_core(
            impl_or_adapter=self._impl(lid),
            ops=ops,
            head_size=self.head_dim,
            num_kv_heads=self.num_kv_heads,
            num_heads=self.num_heads,
            k_bits=int(k),
            v_bits=int(v),
            layout_offsets=layout_offsets(ops, self.num_kv_heads),
            scale=float(self._served[lid].scaling),
            d_pad=self.d_pad,
            device=self.device,
        )
        self._cores[key] = core
        return core

    def _declare(self, allocation: Allocation):
        "Write and load an allocation's calibration store."
        from tkv.runtime.calibration import load_calibration_file

        pinned, bits = allocation_store(self.store, self.basis, allocation)
        tag = hashlib.sha256(allocation.name().encode()).hexdigest()[:16]
        path = self.workdir / "allocations" / f"{tag}.json"
        path.write_text(json.dumps(pinned, sort_keys=True))
        with _DECLARE_LOCK:
            os.environ.update(
                TKV_BITS=bits, TKV_CALIBRATION_FILE=str(path), TKV_CALIBRATION_BASIS=self.basis
            )
            served = load_calibration_file(str(path))
        if served is None or served.allocation is None:
            raise RuntimeError(f"the allocation store {path} did not load as a solved allocation")
        return served, {str(lid): tuple(kv) for lid, kv in served.allocation.items()}

    def _bind_device(self) -> None:
        "Bind the current thread to the backend's CUDA device."
        import torch

        if self.device.type == "cuda":
            torch.cuda.set_device(self.device)

    def apply(self, allocation: Allocation | None) -> None:
        import torch

        from tkv.runtime.layout import slot_bytes

        if self._applied and allocation == self.live:
            return
        self._bind_device()
        active: dict[str, Any] = {}
        if allocation is None:
            from tkv.runtime.bypass_bf16 import BypassBf16Attend
            from tkv.runtime.bypass_slot import bypass_kv_slot

            slot = bypass_kv_slot()
            width = BypassBf16Attend.slot_width_elems(self.num_kv_heads, self.head_dim)
            for lid in self._served:
                active[lid] = self._bypass_core(lid)
                self._cache_for(lid, (self.num_pages, self.page_size, width), slot.cache_dtype)
        else:
            served, widths = self._declare(allocation)
            want = allocation.as_dict()
            if {lid: widths[lid] for lid in self._served} != {
                lid: want[lid] for lid in self._served
            }:
                raise RuntimeError(
                    f"the load path resolved {widths} for allocation {allocation.name()}"
                )
            for lid in self._served:
                k, v = widths[lid]
                active[lid] = self._codec_core(served, lid, k, v)
                nbytes = slot_bytes(self.num_kv_heads, self.head_dim, k, v, page_size=1)
                self._cache_for(lid, (self.num_pages, self.page_size, nbytes), torch.uint8)
        self._active, self.live, self._applied = active, allocation, True

    # ── teacher-forced scoring ─────────────────────────────────────────────

    def _step(self, tokens: list[int], start: int, cache):
        """One forward over ``tokens`` at positions ``[start, start + n)``;
        returns the last position's logits and the model's cache."""
        import torch

        self._meta = step_metadata(
            start=start,
            n=len(tokens),
            page_size=self.page_size,
            block_table=self._block_table,
            pool=self._pool,
            device=self.device,
        )
        ids = torch.tensor([tokens], dtype=torch.long, device=self.device)
        out = self.model(input_ids=ids, past_key_values=cache, use_cache=True, logits_to_keep=1)
        return out.logits[0, -1], out.past_key_values

    def _score_prompt(self, prompt, spec: ScoringSpec) -> PromptScore:
        "Prefill prompt chunks and score the forced continuation."
        # Causal: a step after the last scored position cannot change any scored
        # one, so decoding the rest of the continuation is pure cost (it was most
        # of each row). Positions before the scored range are still stepped --
        # they build the cache the scored ones read.
        ids = list(prompt.prompt_ids)
        forced = list(prompt.forced_ids)[: spec.positions(prompt).stop]
        if len(ids) + len(forced) > self.max_model_len:
            raise ValueError(f"prompt {prompt.idx} does not fit max_model_len {self.max_model_len}")
        cache, logits = None, None
        for s in range(0, len(ids), spec.prefill_chunk):
            logits, cache = self._step(ids[s : s + spec.prefill_chunk], s, cache)
        positions = []
        for p, tid in enumerate(forced):
            if p:
                logits, cache = self._step([forced[p - 1]], len(ids) + p - 1, cache)
            try:
                positions.append(position_score(logits, tid, spec.topk))
            except ValueError as e:
                raise RuntimeError(f"prompt {prompt.idx} position {p}: {e}") from e
        return PromptScore(prompt.idx, tuple(positions))

    def score(self, spec: ScoringSpec) -> ScoreResult:
        import torch

        if spec.prefill_chunk != self.chunk:
            raise ValueError(
                f"this backend was sized for prefill chunks of {self.chunk}; the spec says "
                f"{spec.prefill_chunk}, and positions depend on it"
            )
        if not self._applied:
            raise RuntimeError("score() before apply(): nothing is being served")
        self._bind_device()
        t0 = time.perf_counter()
        with torch.inference_mode():
            out = tuple(self._score_prompt(p, spec) for p in spec.prompts)
        extra = {
            "engine": "hf",
            "allocation": self.live.name() if self.live is not None else "reference",
            "score_seconds": time.perf_counter() - t0,
        }
        return ScoreResult(spec.fingerprint(), out, extra)

    def capture_kv(self, rows: list[list[int]]) -> dict[str, tuple[Any, Any]]:
        "Capture the keys and values received by each served layer."
        qkv = self._capture_impl(rows, include_q=False)
        return {lid: (kv[0], kv[1]) for lid, kv in qkv.items()}

    def capture_qkv(self, rows: list[list[int]]) -> dict[str, tuple[Any, Any, Any]]:
        "Capture the post-RoPE queries, keys, and values received by each served layer."
        return self._capture_impl(rows, include_q=True)

    def _capture_impl(
        self, rows: list[list[int]], *, include_q: bool
    ) -> dict[str, tuple[Any, ...]]:
        import torch

        self._bind_device()
        self.apply(None)
        self._capture = {lid: ([], []) for lid in self._served}
        self._capture_q = {lid: [] for lid in self._served} if include_q else None
        try:
            with torch.inference_mode():
                for row in rows:
                    ids = [int(t) for t in row]
                    if len(ids) > self.max_model_len:
                        raise ValueError(
                            f"a capture prompt of {len(ids)} tokens does not fit "
                            f"max_model_len {self.max_model_len}"
                        )
                    cache = None
                    for s in range(0, len(ids), self.chunk):
                        _, cache = self._step(ids[s : s + self.chunk], s, cache)
            if include_q:
                assert self._capture_q is not None
                return {
                    lid: (torch.cat(self._capture_q[lid]), torch.cat(ks), torch.cat(vs))
                    for lid, (ks, vs) in self._capture.items()
                }
            return {lid: (torch.cat(ks), torch.cat(vs)) for lid, (ks, vs) in self._capture.items()}
        finally:
            self._capture = None
            self._capture_q = None

    def prime(self, widths: Mapping[int, str]) -> None:
        "Compile and autotune kernels for available widths."
        import torch

        from tkv.bundle.schema import codec_for_width

        wrong = {
            int(w): (c, codec_for_width(self.store, self.basis, int(w))) for w, c in widths.items()
        }
        wrong = {w: cc for w, cc in wrong.items() if cc[0] != cc[1]}
        if wrong:
            raise ValueError(f"(asked, served) codec per width differs: {wrong}")
        live, applied = self.live, self._applied
        vocab = int(self.model.config.get_text_config().vocab_size)
        toks = [(7 * i + 1) % vocab for i in range(2 * self.chunk + 2)]
        with torch.inference_mode():
            for k in sorted(widths):
                for v in sorted(widths):
                    self.apply(Allocation.of({lid: (k, v) for lid in self._served}))
                    _, cache = self._step(toks[: self.chunk], 0, None)
                    _, cache = self._step(toks[self.chunk : 2 * self.chunk], self.chunk, cache)
                    self._step(toks[2 * self.chunk : 2 * self.chunk + 1], 2 * self.chunk, cache)
        if applied:
            self._applied = False
            self.apply(live)

    def close(self) -> None:
        for k in ("TKV_BITS", "TKV_CALIBRATION_FILE", "TKV_CALIBRATION_BASIS"):
            os.environ.pop(k, None)
        for m in self._served.values():
            _OWNER.pop(id(m), None)
        self._cores.clear()
        self._kv.clear()
        self._active.clear()
