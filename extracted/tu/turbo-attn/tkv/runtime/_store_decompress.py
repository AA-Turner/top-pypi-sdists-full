# SPDX-License-Identifier: Apache-2.0
"Compress-store and page-decompression methods for TKVCore."

from __future__ import annotations

from dataclasses import replace

import torch

from tkv.core import is_exact_head, lane_dim

#: One fresh-diagonal stash per (device, H_kv, D), shared by every layer. The
#: stash a layer's compress-store writes is read by that same layer's
#: fresh-diagonal attend before the next layer runs (``TKVCore.forward``, one
#: stream), and every compress-store resets it, so layers can share one buffer.
#: A buffer per layer held ``num_layers`` copies of the widest chunk (352 MB on
#: MiniCPM5-2B at an 8k chunk).
_FD_ROT_BUFS: dict[tuple, torch.Tensor] = {}


def shared_fd_rot_buf(n: int, num_kv_heads: int, head_size: int, device) -> torch.Tensor:
    "Return the shared fresh-diagonal stash, growing it as needed."
    key = (str(device), int(num_kv_heads), int(head_size))
    buf = _FD_ROT_BUFS.get(key)
    if buf is None or buf.shape[1] < n:
        from tkv.runtime.memory_plan import persistent_pool

        with persistent_pool():
            buf = torch.empty(
                2,
                max(int(n), 256),
                int(num_kv_heads),
                int(head_size),
                dtype=torch.bfloat16,
                device=device,
            )
        _FD_ROT_BUFS[key] = buf
    return buf


def current_fd_rot_buf(num_kv_heads: int, head_size: int, device) -> torch.Tensor | None:
    "Return the shared stash for this geometry, if present."
    return _FD_ROT_BUFS.get((str(device), int(num_kv_heads), int(head_size)))


def fd_rot_buf_bytes() -> int:
    "Return the total bytes held by shared stashes."
    return int(sum(b.numel() * b.element_size() for b in _FD_ROT_BUFS.values()))


class _StoreDecompressMixin:
    """Lazy compress-store + page-decompress, per-instance state on TKVCore."""

    def compress_store(
        self,
        key: torch.Tensor,
        value: torch.Tensor,
        kv_cache: torch.Tensor,
        slot_mapping: torch.Tensor,
        *,
        emit_rotated: bool = False,
        rotated_into: tuple[torch.Tensor, torch.Tensor] | None = None,
        ring_dst: torch.Tensor | None = None,
        pre=None,
        q_oscar: tuple[torch.Tensor, torch.Tensor] | None = None,
    ) -> torch.Tensor | None:
        """Compress and store new K/V rows. ``emit_rotated`` keeps their rotated copy for this step's
        attention, ``rotated_into`` writes it to the caller's K and V buffers."""
        if self.is_kv_sharing:
            return None
        n = int(key.shape[0] if pre is None else slot_mapping.shape[0])
        ring = self._ring
        if ring is not None and ring_dst is None:
            ring.ring.invalidate(slot_mapping[:n])
            ring = None
        if self._cs_state is None:
            from tkv.runtime.compress_store import CompressStoreState

            self._cs_state = CompressStoreState.from_env(
                ops=self._ops,
                head_size=self._head_size,
                num_kv_heads=self._num_kv_heads,
                k_bits=self._k_bw,
                v_bits=self._v_bw,
                device=key.device,
            )
        if rotated_into is not None:
            k_rot, v_rot = rotated_into
            self._cs_state(
                key, value, kv_cache, slot_mapping, k_rot_out=k_rot, v_rot_out=v_rot,
                ring=ring, ring_dst=ring_dst, pre=pre,
            )  # fmt: skip
        elif emit_rotated:
            # A graph must not retain pointers into the growable eager stash:
            # a later, larger eager chunk replaces that allocation. Allocate
            # inside capture's pool instead; its lifetime and serial reuse
            # are then owned by the graph allocator, like other intermediates.
            capturing = key.is_cuda and torch.cuda.is_current_stream_capturing()
            if capturing:
                buf = torch.empty(
                    2,
                    n,
                    self._num_kv_heads,
                    self._head_size,
                    dtype=torch.bfloat16,
                    device=key.device,
                )
            else:
                buf = shared_fd_rot_buf(n, self._num_kv_heads, self._head_size, key.device)
            k_rot = buf[0, :n]
            v_rot = buf[1, :n]
            self._cs_state(
                key,
                value,
                kv_cache,
                slot_mapping,
                k_rot_out=k_rot,
                v_rot_out=v_rot,
                ring=ring,
                ring_dst=ring_dst,
                pre=pre,
            )
            self._fd_rot_stash = (k_rot, v_rot, n)
        else:
            self._fd_rot_stash = None
            return self._cs_state(
                key,
                value,
                kv_cache,
                slot_mapping,
                ring=ring,
                ring_dst=ring_dst,
                pre=pre,
                q_oscar=q_oscar,
            )
        return None

    def _store_step(
        self, query, key, value, kv_cache, attn_metadata, num_actual_tokens, emit_rotated
    ) -> None:
        "Compress and store the current forward step's K/V data."
        ring_dst = getattr(attn_metadata, "_tq_ring_dst", None)
        recent_ring = getattr(self, "_recent_ring", None)
        if (
            ring_dst is None
            and recent_ring is not None
            and getattr(recent_ring.plan, "policy", "fifo") == "comb"
            and num_actual_tokens > int(attn_metadata.seq_lens.shape[0])
        ):
            ring_dst = recent_ring.rows_for_step(
                attn_metadata,
                attn_metadata.slot_mapping[:num_actual_tokens],
                query=query[:num_actual_tokens],
                key=key[:num_actual_tokens],
            )
        q_oscar = (
            None if emit_rotated else self._decode_q_oscar(query, attn_metadata, num_actual_tokens)
        )
        q_pre = self.compress_store(
            key[:num_actual_tokens],
            value[:num_actual_tokens],
            kv_cache,
            attn_metadata.slot_mapping,
            emit_rotated=emit_rotated,
            ring_dst=ring_dst,
            q_oscar=q_oscar,
        )
        self._q_oscar_pre = None if q_pre is None else (q_oscar[0], q_pre)

    def _decode_q_oscar(self, query, attn_metadata, num_actual_tokens):
        "Return query rotation inputs when eligible, or None."
        if not (
            getattr(self, "_fuse_oscar", False)
            and not self._fuse_q_rot
            and self._decode_attend is not None
            and query.dim() == 3
            and num_actual_tokens == int(attn_metadata.seq_lens.shape[0])
            and int(attn_metadata.max_query_len) == 1
        ):
            return None
        if self._rotation_state is None:
            self._build_rotation_state(query.device)
        return (query[:num_actual_tokens], self._rotation_state.oscar_q_matrix(query.dtype))

    def attach_ring(self, ring) -> None:
        "Attach a ring for this layer's decode reads and writes."
        if self._head_size != self._d_pad or is_exact_head(self._head_size):
            raise ValueError(
                "ring: a padded or exact head dim has no s8 ring (the decode reads "
                f"{lane_dim(self._head_size)} lanes, not head_size={self._head_size})"
            )
        if ring.q.shape[2:] != (self._num_kv_heads, self._head_size):
            raise ValueError("ring: layer rows must be (2, rows, H_kv, head_size)")
        self._ring = ring
        self.route_spec = replace(self.route_spec, ring_w=int(ring.ring.w))

    #: The name the first (BF16) form of the ring was attached by.
    attach_bf16_ring = attach_ring

    def decompress_pages(
        self,
        kv_cache: torch.Tensor,
        block_table: torch.Tensor,
        seq_lens: torch.Tensor,
        dtype: torch.dtype,
        *,
        raw: bool = False,
        max_seq_len: int | None = None,
    ):
        """Decompress referenced pages into the shared workspace.

        Lazy-builds :class:`DecompressState` on first call. Returns
        ``(compact_k, compact_v, compact_kv, remapped_block_table)``.
        """
        self._bind_cache_layout(kv_cache)
        if self._decompress_state is None:
            from tkv.runtime.decompress import DecompressState

            (k_po, k_no, v_po, v_no, k_pd, v_pd) = self._layout_offsets
            self._decompress_state = DecompressState(
                ops=self._ops,
                num_kv_heads=self._num_kv_heads,
                head_size=self._head_size,
                d_pad=self._d_pad,
                k_bits=self._k_bw,
                v_bits=self._v_bw,
                k_packed_dim=k_pd,
                v_packed_dim=v_pd,
                k_norm_off=k_no,
                v_packed_off=v_po,
                v_norm_off=v_no,
            )
        return self._decompress_state(
            kv_cache,
            block_table,
            seq_lens,
            dtype,
            raw=raw,
            max_seq_len=max_seq_len,
        )
