# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"SGLang attention backend for MLA models using TKV caches."

from __future__ import annotations

import logging
from types import SimpleNamespace
from typing import Any

import torch
from sglang.kernels.ops.attention.decode_attention import decode_attention_fwd
from sglang.kernels.ops.attention.extend_attention import extend_attention_fwd
from sglang.kernels.ops.attention.metadata import get_num_kv_splits_triton
from sglang.kernels.ops.kvcache.kv_indices import create_flashinfer_kv_indices_triton
from sglang.srt.layers.attention.base_attn_backend import AttentionBackend
from sglang.srt.utils.common import get_device_core_count

from tkv.config import resolve_mla_prefill_impl
from tkv.integrations.sglang._adapter import refuse_unscored_mla_layer
from tkv.integrations.sglang._args import runner_args
from tkv.integrations.sglang._metadata import host_step_lengths
from tkv.integrations.sglang.mla_pool import TkvMLAPool
from tkv.runtime.host_mirror import host_max
from tkv.runtime.mla import fused_decode

logger = logging.getLogger(__name__)

# Phase-1 split ceiling for the bypass decode kernel. SGLang's own default
# for --triton-attention-num-kv-splits; the fp32 partial-output buffer is
# (bs, heads, splits, kv_lora_rank) so this directly sizes a persistent
# allocation.
_MAX_KV_SPLITS = 8


class TkvMLAAttnBackend(AttentionBackend):
    """SGLang attention backend for MLA layers on a :class:`TkvMLAPool`."""

    def __init__(self, runner: Any) -> None:
        self.runner = runner
        self.device = runner.device
        self.pool: TkvMLAPool = runner.token_to_kv_pool
        if not isinstance(self.pool, TkvMLAPool):
            raise RuntimeError(
                f"TkvMLAAttnBackend expects a TkvMLAPool, got {type(self.pool).__name__}."
            )
        self._bypass = bool(self.pool.tkv_bypass)
        self.token_to_kv_pool = self.pool
        self.req_to_token_pool = runner.req_to_token_pool
        self.req_to_token = self.req_to_token_pool.req_to_token
        self.max_context_len = int(self.req_to_token.shape[1])
        self.needs_cpu_seq_lens = True
        # Read by SGLang's hybrid-attention wrapper, which exposes it as a
        # property delegating to the full-attention backend.
        self.data_type = runner.kv_cache_dtype
        self.forward_metadata: Any = None

        self.kv_lora_rank = int(self.pool.kv_lora_rank)
        self.qk_rope_head_dim = int(self.pool.qk_rope_head_dim)
        self.kv_cache_dim = self.kv_lora_rank + self.qk_rope_head_dim
        from sglang.srt.runtime_context import get_parallel

        self.num_q_heads = int(
            runner.model_config.get_num_attention_heads(get_parallel().attn_tp_size)
        )
        self._use_gather_kernel = resolve_mla_prefill_impl() != "reference"

        # Worst-case decode batch. Every persistent buffer below is sized
        # to it ONCE: growing one after CUDA-graph capture would leave the
        # captured kernels pointing at freed memory.
        sa = runner_args(runner)
        self.max_bs = (
            int(getattr(sa, "max_running_requests", 0) or 0)
            or int(getattr(runner, "max_running_requests", 0) or 0)
            or 1
        )
        #: Layers already judged by :meth:`_refuse_unscored`.
        self._scored_layers: set[int] = set()
        self._decode_buffers: SimpleNamespace | None = None
        self._cg: SimpleNamespace | None = None
        # Per-layer prefix dequant workspace, grown on the eager extend
        # path only (extend batches are never CUDA-graph captured).
        self._prefix_ws: torch.Tensor | None = None
        self._device_core_count = get_device_core_count(getattr(runner, "gpu_id", 0))
        logger.info(
            "TKV/SGLang MLA attention backend: mode=%s kv_lora_rank=%d "
            "qk_rope_head_dim=%d gather=%s",
            "tkv-bypass" if self._bypass else "codec",
            self.kv_lora_rank,
            self.qk_rope_head_dim,
            "kernel" if self._use_gather_kernel else "reference",
        )

    # ── Metadata ──────────────────────────────────────────────────────

    def init_forward_metadata(self, forward_batch: Any) -> None:
        fb = forward_batch
        if fb.forward_mode.is_idle():
            return
        seq_lens = fb.seq_lens
        bs = int(seq_lens.shape[0])
        dev = seq_lens.device
        block_table = self.req_to_token[fb.req_pool_indices].to(torch.int32)

        if fb.forward_mode.is_decode_or_idle():
            max_seq_len = self._host_max(fb, seq_lens)
            self.forward_metadata = self._decode_metadata(
                bs=bs,
                seq_lens=seq_lens.to(torch.int32),
                # One page per token, so the reachable page count IS the
                # longest sequence. Narrowing here bounds the CSR scratch
                # the decode kernel allocates per call.
                block_table=block_table[:, :max_seq_len],
                req_pool_indices=fb.req_pool_indices,
                max_seq_len=max_seq_len,
            )
            return

        q_lens = self._query_lens(fb, bs, dev)
        kv_lens = seq_lens.to(torch.int32)
        if fb.forward_mode.is_target_verify():
            kv_lens = kv_lens + int(fb.spec_info.draft_token_num)
        prefix_lens = kv_lens - q_lens
        qo_indptr = torch.zeros(bs + 1, dtype=torch.int32, device=dev)
        torch.cumsum(q_lens, dim=0, out=qo_indptr[1:])
        kv_indptr = torch.zeros(bs + 1, dtype=torch.int32, device=dev)
        torch.cumsum(prefix_lens, dim=0, out=kv_indptr[1:])
        host = host_step_lengths(fb, bs)
        sum_prefix = self._host_sum_prefix(fb, host)
        self.forward_metadata = SimpleNamespace(
            is_decode=False,
            qo_indptr=qo_indptr,
            kv_indptr=kv_indptr,
            kv_indices=self._extend_kv_indices(
                bs, prefix_lens, fb.req_pool_indices, kv_indptr, sum_prefix
            ),
            token_to_seq=(
                None
                if (self._bypass or sum_prefix == 0)
                else torch.repeat_interleave(
                    torch.arange(bs, dtype=torch.int32, device=dev),
                    prefix_lens,
                    output_size=sum_prefix,
                )
            ),
            block_table=block_table,
            seq_lens=kv_lens,
            sum_prefix=sum_prefix,
            max_extend_len=host.max_query_len if bs else 0,
            max_seq_len=0,
        )

    def _decode_metadata(
        self,
        *,
        bs: int,
        seq_lens: torch.Tensor,
        block_table: torch.Tensor,
        req_pool_indices: torch.Tensor,
        max_seq_len: int,
    ) -> SimpleNamespace:
        meta = SimpleNamespace(
            is_decode=True,
            qo_indptr=None,
            kv_indptr=None,
            kv_indices=None,
            token_to_seq=None,
            block_table=block_table,
            seq_lens=seq_lens,
            sum_prefix=0,
            max_extend_len=1,
            max_seq_len=max_seq_len,
        )
        if self._bypass and bs > 0:
            buf = self._ensure_decode_buffers()
            meta.kv_indptr = buf.kv_indptr[: bs + 1]
            self._fill_decode_kv_indices(bs, seq_lens, req_pool_indices, buf)
            meta.kv_indices = buf.kv_indices
            meta.num_kv_splits = buf.num_kv_splits[:bs]
            meta.attn_logits = buf.attn_logits[:bs]
            meta.attn_lse = buf.attn_lse[:bs]
        return meta

    @staticmethod
    def _query_lens(fb: Any, bs: int, dev: torch.device) -> torch.Tensor:
        if fb.forward_mode.is_target_verify():
            return torch.full(
                (bs,), int(fb.spec_info.draft_token_num), dtype=torch.int32, device=dev
            )
        return fb.extend_seq_lens.to(torch.int32)

    def _host_max(self, fb: Any, seq_lens: torch.Tensor) -> int:
        "Return the maximum sequence length for a decode batch."
        cpu = getattr(fb, "seq_lens_cpu", None)
        if cpu is not None and int(cpu.shape[0]) >= int(seq_lens.shape[0]):
            return host_max(cpu[: int(seq_lens.shape[0])], "ForwardBatch.seq_lens_cpu")
        return self.max_context_len

    @staticmethod
    def _host_sum_prefix(fb: Any, host: Any) -> int:
        "Return the number of cached prefix tokens in an extend batch."
        if host.kv_lens is not None:
            return sum(host.kv_lens) - host.num_tokens
        total = getattr(fb, "seq_lens_sum", None)
        if total is None:
            raise RuntimeError(
                "TKV MLA extend: the batch carries no host sequence lengths "
                "(seq_lens_cpu / seq_lens_sum), and the prefix workspace is sized "
                "from them. This backend sets needs_cpu_seq_lens; a batch built "
                "without them cannot be served without a device read."
            )
        if fb.forward_mode.is_target_verify():
            total = int(total) + int(fb.spec_info.draft_token_num) * int(fb.seq_lens.shape[0])
        return int(total) - host.num_tokens

    def _extend_kv_indices(
        self,
        bs: int,
        prefix_lens: torch.Tensor,
        req_pool_indices: torch.Tensor,
        kv_indptr: torch.Tensor,
        sum_prefix: int,
    ) -> torch.Tensor:
        "Return KV row indices for the extend kernel's cached prefix."
        dev = prefix_lens.device
        if sum_prefix == 0:
            return torch.empty(0, dtype=torch.int32, device=dev)
        if not self._bypass:
            return torch.arange(sum_prefix, dtype=torch.int32, device=dev)
        kv_indices = torch.empty(sum_prefix, dtype=torch.int32, device=dev)
        create_flashinfer_kv_indices_triton[(bs,)](
            self.req_to_token,
            req_pool_indices,
            prefix_lens,
            kv_indptr,
            None,
            kv_indices,
            self.req_to_token.stride(0),
        )
        return kv_indices

    # ── Bypass decode scratch ─────────────────────────────────────────

    def _ensure_decode_buffers(self) -> SimpleNamespace:
        if self._decode_buffers is None:
            dev = self.device
            self._decode_buffers = SimpleNamespace(
                kv_indptr=torch.zeros(self.max_bs + 1, dtype=torch.int32, device=dev),
                kv_indices=torch.zeros(
                    self.max_bs * self.max_context_len, dtype=torch.int32, device=dev
                ),
                num_kv_splits=torch.empty(self.max_bs, dtype=torch.int32, device=dev),
                attn_logits=torch.empty(
                    (self.max_bs, self.num_q_heads, _MAX_KV_SPLITS, self.kv_lora_rank),
                    dtype=torch.float32,
                    device=dev,
                ),
                attn_lse=torch.empty(
                    (self.max_bs, self.num_q_heads, _MAX_KV_SPLITS),
                    dtype=torch.float32,
                    device=dev,
                ),
            )
        return self._decode_buffers

    def _fill_decode_kv_indices(
        self,
        bs: int,
        seq_lens: torch.Tensor,
        req_pool_indices: torch.Tensor,
        buf: SimpleNamespace,
    ) -> None:
        kv_indptr = buf.kv_indptr[: bs + 1]
        kv_indptr[0] = 0
        torch.cumsum(seq_lens[:bs], dim=0, out=kv_indptr[1:])
        create_flashinfer_kv_indices_triton[(bs,)](
            self.req_to_token,
            req_pool_indices[:bs],
            seq_lens[:bs],
            kv_indptr,
            None,
            buf.kv_indices,
            self.req_to_token.stride(0),
        )
        get_num_kv_splits_triton[(1,)](
            buf.num_kv_splits[:bs],
            seq_lens[:bs],
            bs,
            1,
            self.num_q_heads,
            1,
            _MAX_KV_SPLITS,
            self._device_core_count,
            MAX_NUM_SEQ=256,
        )

    # ── CUDA graph ────────────────────────────────────────────────────

    def get_cuda_graph_seq_len_fill_value(self) -> int:
        return 1

    def init_cuda_graph_state(self, max_bs: int, max_num_tokens: int, **_kw: Any) -> None:
        """Allocate the persistent decode buffers the captured graphs bind to."""
        self.max_bs = max(self.max_bs, int(max_bs))
        self._cg = SimpleNamespace(
            block_table=torch.zeros(
                (self.max_bs, self.max_context_len), dtype=torch.int32, device=self.device
            ),
            seq_lens=torch.ones(self.max_bs, dtype=torch.int32, device=self.device),
        )
        self._ensure_decode_buffers()

    def init_forward_metadata_out_graph(self, forward_batch: Any, in_capture: bool = False) -> None:
        "Refresh persistent buffers and bind metadata to them."
        if self._cg is None:
            raise RuntimeError(
                "init_cuda_graph_state must run before init_forward_metadata_out_graph"
            )
        fb = forward_batch
        if not fb.forward_mode.is_decode_or_idle():
            self.init_forward_metadata(fb)
            return
        bs = int(fb.batch_size)
        self._cg.block_table[:bs].copy_(self.req_to_token[fb.req_pool_indices[:bs]])
        self._cg.seq_lens[:bs].copy_(fb.seq_lens[:bs])
        self.forward_metadata = self._decode_metadata(
            bs=bs,
            seq_lens=self._cg.seq_lens[:bs],
            block_table=self._cg.block_table[:bs],
            req_pool_indices=fb.req_pool_indices,
            # Capture-time bound; replays with a longer sequence keep the
            # captured split count, which changes only how the KV range is
            # partitioned, never the result.
            max_seq_len=self.max_context_len,
        )

    def init_forward_metadata_in_graph(self, forward_batch: Any) -> None:
        "Initialize metadata for graph execution."
        return None

    # ── Forward ───────────────────────────────────────────────────────

    def _refuse_unscored(self, layer: Any) -> None:
        "Reject codec-path layers with unsupported soft-cap settings."
        if self._bypass or layer.layer_id in self._scored_layers:
            return
        refuse_unscored_mla_layer(layer)
        self._scored_layers.add(layer.layer_id)

    def forward_decode(
        self,
        q: torch.Tensor,
        k: torch.Tensor | None,
        v: torch.Tensor | None,
        layer: Any,
        forward_batch: Any,
        save_kv_cache: bool = True,
        **_unused: Any,
    ) -> torch.Tensor:
        self._refuse_unscored(layer)
        meta = self.forward_metadata
        if save_kv_cache and k is not None:
            self.pool.set_kv_buffer(layer, forward_batch.out_cache_loc, k, v)
        h = int(layer.tp_q_head_num)
        q3 = q.contiguous().view(-1, h, int(layer.qk_head_dim))
        if self._bypass:
            out = torch.empty((q3.shape[0], h, self.kv_lora_rank), dtype=q.dtype, device=q.device)
            decode_attention_fwd(
                q3,
                self.pool.get_key_buffer(layer.layer_id),
                self.pool.get_value_buffer(layer.layer_id),
                out,
                meta.kv_indptr,
                meta.kv_indices,
                meta.attn_logits,
                meta.attn_lse,
                meta.num_kv_splits,
                _MAX_KV_SPLITS,
                float(layer.scaling),
                1.0,
                1.0,
                logit_cap=float(layer.logit_cap or 0.0),
                has_mla=True,
            )
            return out.view(-1, h * self.kv_lora_rank)
        out = fused_decode(
            codec=self.pool.codec_of(layer.layer_id),
            ql_nope=q3[..., : self.kv_lora_rank],
            q_pe=q3[..., self.kv_lora_rank :],
            kv_cache=self.pool.slab_of(layer.layer_id),
            block_table=meta.block_table,
            seq_lens=meta.seq_lens,
            scale=float(layer.scaling),
            page_size=1,
            out_dtype=q.dtype,
            max_seq_len=meta.max_seq_len,
        )
        return out.view(-1, h * self.kv_lora_rank)

    def forward_extend(
        self,
        q: torch.Tensor,
        k: torch.Tensor | None,
        v: torch.Tensor | None,
        layer: Any,
        forward_batch: Any,
        save_kv_cache: bool = True,
        **_unused: Any,
    ) -> torch.Tensor:
        self._refuse_unscored(layer)
        meta = self.forward_metadata
        if save_kv_cache and k is not None:
            self.pool.set_kv_buffer(layer, forward_batch.out_cache_loc, k, v)
        h = int(layer.tp_q_head_num)
        qk_d = int(layer.qk_head_dim)
        v_d = int(layer.v_head_dim)
        kv_h = int(layer.tp_k_head_num)
        q3 = q.contiguous().view(-1, h, qk_d)
        out = torch.empty((q3.shape[0], h, v_d), dtype=q.dtype, device=q.device)
        if meta.sum_prefix and qk_d != self.kv_cache_dim:
            # The non-absorbed (MHA) shapes carry per-head K/V that the
            # latent pool cannot reconstruct. SGLang only dispatches them
            # when every prefix length is zero; a non-zero prefix here
            # means the dispatch changed and the prefix would be read as
            # garbage.
            raise RuntimeError(
                f"TKV MLA extend got non-absorbed head dims (qk={qk_d}, v={v_d}) "
                f"with {meta.sum_prefix} prefix tokens to read. The shared-KV "
                f"pool stores latent vectors of width {self.kv_cache_dim}; only "
                f"the absorbed MLA path can read them."
            )
        k_buffer, v_buffer = self._extend_kv_buffers(layer, meta, q.dtype)
        extend_attention_fwd(
            q3,
            k.contiguous().view(-1, kv_h, qk_d),
            v.contiguous().view(-1, kv_h, v_d),
            out,
            k_buffer,
            v_buffer,
            meta.qo_indptr,
            meta.kv_indptr,
            meta.kv_indices,
            None,
            True,
            None,
            meta.max_extend_len,
            1.0,
            1.0,
            sm_scale=float(layer.scaling),
            logit_cap=float(layer.logit_cap or 0.0),
            page_size=1,
        )
        return out.view(-1, h * v_d)

    def _extend_kv_buffers(self, layer: Any, meta: Any, dtype: torch.dtype):
        "Return KV buffers containing the prefix read by the extend kernel."
        if self._bypass:
            return (
                self.pool.get_key_buffer(layer.layer_id),
                self.pool.get_value_buffer(layer.layer_id),
            )
        n = int(meta.sum_prefix)
        if n == 0:
            empty = torch.empty((0, 1, self.kv_cache_dim), dtype=torch.bfloat16, device=self.device)
            return empty, empty[..., : self.kv_lora_rank]
        ws = self._ensure_prefix_workspace(n)
        from tkv.runtime.mla import gather_dequant

        gather_dequant(
            codec=self.pool.codec_of(layer.layer_id),
            kv_cache=self.pool.slab_of(layer.layer_id),
            dst=ws,
            block_table=meta.block_table,
            cu_seq_lens=meta.kv_indptr,
            token_to_seq=meta.token_to_seq,
            num_tokens=n,
            use_kernel=self._use_gather_kernel,
        )
        # The gather writes bf16 by contract; the extend kernel dots the
        # buffer against a query in the model's dtype, so an fp16
        # deployment needs the cast.
        rows = ws[:n].to(dtype).view(n, 1, self.kv_cache_dim)
        return rows, rows[..., : self.kv_lora_rank]

    def _ensure_prefix_workspace(self, num_tokens: int) -> torch.Tensor:
        ws = self._prefix_ws
        if ws is None or ws.shape[0] < num_tokens:
            ws = torch.empty(
                (num_tokens, self.kv_cache_dim),
                dtype=torch.bfloat16,
                device=self.device,
            )
            self._prefix_ws = ws
        return ws
