# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Selects prefill chunks aligned to whole CTA waves."

from __future__ import annotations

from math import gcd

# ── Prefill chunk wave alignment ──────────────────────────────────────
#
# The int8 prefill grid is ``ceil(total_q * G / tile_m) * H_kv * B`` CTAs
# (``_turbo_attn_int8.cu``, the ``dim3 grid`` at the end of
# ``ni8_prefill_forward``), and ``G * H_kv == H_q``, so with whole m-blocks a
# single-sequence launch is ``total_q * H_q / tile_m`` CTAs — set by the
# per-rank QUERY head count and the token count, not by the KV grouping. The
# CTA is smem-bound to one per SM (see ``_MTP_PREFILL_WAVES`` above), so that
# count wants to be a whole multiple of the SM count or the last wave runs
# part-empty.
#
# ``total_q`` is the prefill CHUNK, which is a host-side scheduler knob. That
# makes wave alignment reachable without splitting the KV range: no partial
# arena, no combine pass, no kernel change. The split-KV lever buys the same
# grid width but pays ``num_splits * total_q * H_q * D`` fp32 of partials —
# affordable for an MTP-verify chunk of a few dozen rows, not for a prefill
# chunk of thousands.


def wave_aligned_prefill_chunk(
    requested_chunk: int,
    *,
    num_q_heads: int,
    num_kv_heads: int,
    tile_m: int,
    sm_count: int,
    max_chunk: int,
) -> int:
    "Selects the nearest chunk with full tiles and a whole-wave CTA grid, or returns the requested chunk if none qualifies."
    requested = int(requested_chunk)
    h_q, h_kv, tm, sms = int(num_q_heads), int(num_kv_heads), int(tile_m), int(sm_count)
    if requested <= 0 or h_kv <= 0 or tm <= 0 or sms <= 0 or h_q % h_kv:
        return requested
    gqa = h_q // h_kv
    if gqa <= 0:
        return requested
    step = tm // gcd(gqa, tm)  # the shortest chunk that fills whole m-blocks
    best = None
    for chunk in range(step, max(int(max_chunk), requested) + 1, step):
        if (chunk * gqa // tm) * h_kv % sms:
            continue
        key = (abs(chunk - requested), chunk)
        if best is None or key < best[0]:
            best = (key, chunk)
    return best[1] if best is not None else requested
