# SPDX-License-Identifier: Apache-2.0
"Fresh-diagonal hybrid prefill support for TKVCore."

from __future__ import annotations

import logging
from typing import Any

import torch

from tkv.config import tkv_flags

logger = logging.getLogger(__name__)

# Layer classes already named in the INFO log: one line per class per process,
# not one per layer per step.
_DECLINE_LOGGED: set[str] = set()


def _log_decline_once(layer_class: str, detail: str) -> None:
    if layer_class in _DECLINE_LOGGED:
        return
    _DECLINE_LOGGED.add(layer_class)
    logger.info(
        "fresh-diagonal off for %s layers (%s): the current prefill chunk is "
        "attended from its quantized cache codes on these layers, as with "
        "TKV_FRESH_DIAGONAL=0; layers where it is on attend it in bf16",
        layer_class,
        detail,
    )


def batch_has_cached_prefix(attn_metadata: Any) -> bool:
    "Whether any row has a cached prefix."
    verdict = getattr(attn_metadata, "_tq_bypass_safe", None)
    if verdict is None:
        raise RuntimeError(
            "fresh-diagonal prefill needs the host metadata _tq_bypass_safe (every row "
            "first-chunk) on the step. The batch builder publishes it from its host "
            "mirrors; deriving it here would read seq_lens / query_start_loc off the "
            "device."
        )
    return not verdict


def _seam_tensors(attn_metadata: Any, seq_lens, qsl, dev) -> tuple:
    "Compute per-sequence cached lengths and fresh offsets."
    memo = getattr(attn_metadata, "_tq_fd_seam", None)
    if memo is not None and memo[0] is seq_lens and memo[1] is qsl and memo[2] == dev:
        return memo[3], memo[4]
    query_len = (qsl[1:] - qsl[:-1]).to(torch.int64)
    past_len = (seq_lens.to(torch.int64) - query_len).clamp_min_(0)
    cached_len_i32 = past_len.to(device=dev, dtype=torch.int32)
    fresh_off_i32 = (qsl[:-1].to(torch.int64) - past_len).to(device=dev, dtype=torch.int32)
    try:
        attn_metadata._tq_fd_seam = (seq_lens, qsl, dev, cached_len_i32, fresh_off_i32)
    except AttributeError:  # a slotted or frozen metadata: recompute per layer
        pass
    return cached_len_i32, fresh_off_i32


class _FreshDiagonalMixin:
    """Fresh-diagonal continuation-prefill eligibility + hybrid attend,
    mixed into :class:`tkv.runtime.attention.TKVCore`."""

    def _fresh_diagonal_eligible(self) -> bool:
        "Whether fresh-diagonal hybrid attention is eligible for this layer."
        if not tkv_flags().fresh_diagonal:
            return False
        # Capability gate FIRST: test stubs and other engines lack
        # ``supports_fresh_diagonal`` -> decline before touching any
        # layer-geometry attribute.
        if self._prefill_attend is None or not getattr(
            self._prefill_attend, "supports_fresh_diagonal", False
        ):
            return False
        if not self._bypass_enabled or self.is_kv_sharing:
            return False
        declined = self._fresh_diagonal_layer_decline()
        if declined is not None:
            _log_decline_once(*declined)
            return False
        return True

    def _fresh_diagonal_layer_decline(self) -> tuple[str, str] | None:
        "Return decline details for unsupported layers, or None."
        if self._sliding_window is not None:
            return ("sliding-window", "the window and seam geometry is not wired")
        if self._head_size > 256:
            return ("head_dim>256", "the hybrid loader serves D<=256")
        if not (2 <= self._k_bw <= 8) or not (2 <= self._v_bw <= 8):
            return ("bit-width", "codec width outside 2..8")
        _impl = getattr(self._prefill_attend, "_impl", None)
        if _impl is not None and getattr(_impl, "_attn_sink", None) is not None:
            return ("attention-sink", "unvalidated with the hybrid fill")
        if _impl is not None and getattr(_impl, "_rel_bias", None) is not None:
            return ("relative-bias", "the hybrid fill has no relative-bias build")
        return None

    def emit_rotated_for(self, attn_metadata: Any, num_tokens: int | None = None) -> bool:
        """Whether compression should emit the rotated chunk for this step.

        A verify step of ``num_tokens`` rows reads its own rows back as codes on every route, so
        the chunk would be written for nobody.
        """
        return (
            int(attn_metadata.max_query_len) > 1
            and not (num_tokens is not None and self._is_verify(attn_metadata, int(num_tokens)))
            and self._head_size == self._d_pad
            and self._fresh_diagonal_eligible()
        )

    def _attend_fresh_diagonal(
        self,
        q_rot: torch.Tensor,
        raw_query: torch.Tensor,
        key: torch.Tensor,
        value: torch.Tensor,
        kv_cache: torch.Tensor,
        attn_metadata: Any,
        out_3d: torch.Tensor,
        num_actual_tokens: int,
        *,
        decode_rows=None,
    ) -> bool:
        "Attend using fresh current-chunk K/V and cached-prefix seam metadata; return whether handled."
        n = int(num_actual_tokens)
        dev = q_rot.device
        seq_lens = attn_metadata.seq_lens
        qsl = attn_metadata.query_start_loc
        assert qsl is not None, "fresh-diagonal requires query_start_loc"

        if n == 0 or not batch_has_cached_prefix(attn_metadata):
            # No cached prefix anywhere → really a first-chunk batch; let
            # the unified/bypass path handle it (nothing hybrid to read).
            # The verdict is the step's host-side flag, not a device probe.
            return False
        cached_len_i32, fresh_off_i32 = _seam_tensors(attn_metadata, seq_lens, qsl, dev)

        # Fresh current chunk → codec basis. Preferred source: the
        # compress-emitted stash (compress_store(emit_rotated=True) had
        # the fused WHT write the rotated chunk as a side output — zero
        # extra launches). Fallback (a caller that wrote the cache
        # without the emit hint, e.g. the pool's own ``set_kv_buffer``
        # hook, or a padded step whose stash row count disagrees with
        # this step's ``n``): two
        # (n, H_kv, D) x (D, D) matmuls, the same per-chunk cost the Q
        # side already pays for rotate_q. .contiguous() guards the
        # upstream .view() tensors (never feed
        # non-contiguous K/V to an attention kernel).
        stash = getattr(self, "_fd_rot_stash", None)
        if stash is not None and stash[2] == n:
            k_rot, v_rot = stash[0], stash[1]
            self._fd_rot_stash = None  # one-step-deep; consume once
        else:
            k_rot = self.rotate_k_fresh(key[:n].contiguous())
            v_rot = self.rotate_v_fresh(value[:n].contiguous())

        return self._prefill_attend(
            q_rot,
            kv_cache,
            attn_metadata,
            out_3d,
            n,
            fresh_key=k_rot,
            fresh_value=v_rot,
            fresh_cached_len=cached_len_i32,
            fresh_off=fresh_off_i32,
            **({"decode_rows": decode_rows} if decode_rows is not None else {}),
        )
