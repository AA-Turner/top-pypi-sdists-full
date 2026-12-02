# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Tests soft-capping and ALiBi accuracy in the int8 prefill kernel."

from __future__ import annotations

import math

import pytest
import torch

from tkv.kernels.cuda.prefill._tq4_test_codec import KCENT
from tkv.kernels.cuda.prefill.tests.test_turbo_attn_int8_parity import (
    BS,
    _cell,
    _fresh,
    _side_codes,
)
from tkv.kernels.cuda.prefill.turbo_attn_int8 import (
    DEFAULT_TILE,
    PREDEC_TILE,
    VERIFY_TILE,
    turbo_attn_int8_paged_varlen,
)
from tkv.kernels.cuda_compress_store import fused_cs_layout

pytestmark = pytest.mark.skipif(not torch.cuda.is_available(), reason="needs a GPU")

#: The modifier may cost at most this factor of the cell's own no-modifier
#: error, plus ABS_SLACK. Soft-capping flattens the score range and ALiBi
#: sharpens the row toward its nearest keys; both move how much probability
#: mass the u8 P quantiser sees per key, so the floor is not exactly the same
#: number, but it is the same quantiser.
FLOOR_SLACK = 1.5
ABS_SLACK = 0.002
#: Soft-cap value, and the gain applied to the cells' queries so that the
#: scores reach the saturating part of tanh: the shared cell builder draws Q at
#: a scale where a cap of this size would be inert, and an inert cap makes
#: "matches the reference" vacuous.
CAP = 3.0
Q_GAIN = 12.0


def _slopes(h_q: int, device) -> torch.Tensor:
    """The standard geometric ALiBi slopes 2^(-8 i / H), i = 1..H."""
    return torch.tensor(
        [2.0 ** (-8.0 * (i + 1) / h_q) for i in range(h_q)], device=device, dtype=torch.float32
    )


def _decoded_kv(kv_cache, block_table, seq_lens, h_kv, cent, head_dim):
    """Per sequence: (K, V) as the kernel reads them, (S, H_kv, D) fp32."""
    layout = fused_cs_layout(h_kv, head_dim * 4 // 8, head_dim * 4 // 8, page_size=1)
    out = []
    for b in range(len(seq_lens)):
        total = int(seq_lens[b])
        pages = block_table[b, : (total + BS - 1) // BS].long()
        rows = kv_cache[pages].reshape(-1, layout["total_bytes"])[:total]
        sides = []
        for off_packed, off_norm in (
            (layout["k_packed_off"], layout["k_norm_off"]),
            (layout["v_packed_off"], layout["v_norm_off"]),
        ):
            pd = head_dim * 4 // 8
            packed = rows[:, off_packed : off_packed + h_kv * pd].reshape(total, h_kv, pd)
            code8, unit = _side_codes(packed, 4, head_dim, cent, False)
            norm = (
                rows[:, off_norm : off_norm + h_kv * 2]
                .contiguous()
                .view(torch.bfloat16)
                .reshape(total, h_kv)
                .float()
            )
            sides.append(code8.float() * (norm * unit)[..., None])
        out.append(tuple(sides))
    return out


def _reference(q, cu_q, kv, seq_lens, fresh, *, softcap, slopes, causal, wsl):
    """fp32 attention over the decoded keys (and the bf16 fresh chunk)."""
    h_q, head_dim = q.shape[1], q.shape[2]
    h_kv = kv[0][0].shape[1]
    g = h_q // h_kv
    scale = 1.0 / math.sqrt(head_dim)
    out = torch.empty(q.shape, dtype=torch.float32, device=q.device)
    for b, (k, v) in enumerate(kv):
        lo, hi = int(cu_q[b]), int(cu_q[b + 1])
        total = int(seq_lens[b])
        s_q = hi - lo
        k, v = k.clone(), v.clone()
        if fresh:
            cached = int(fresh["fresh_cached_len"][b])
            fo = int(fresh["fresh_off"][b])
            k[cached:] = fresh["fresh_key"][cached + fo : total + fo].float()
            v[cached:] = fresh["fresh_value"][cached + fo : total + fo].float()
        qpos = torch.arange(s_q, device=q.device)[:, None] + (total - s_q)
        kpos = torch.arange(total, device=q.device)[None, :]
        for h in range(h_q):
            s = (q[lo:hi, h].float() @ k[:, h // g].T) * scale
            if softcap:
                s = softcap * torch.tanh(s / softcap)
            if slopes is not None:
                s = s + slopes[h] * (kpos - qpos).float()
            hidden = (kpos > qpos) if causal else torch.zeros_like(s, dtype=torch.bool)
            if wsl >= 0:
                hidden = hidden | (kpos < qpos - wsl)
            s = s.masked_fill(hidden, -float("inf"))
            out[lo:hi, h] = torch.softmax(s, dim=-1) @ v[:, h // g]
    return out


def _kernel(q, kv_cache, block_table, seq_lens, cu_q, h_kv, cent, head_dim, **kw):
    layout = fused_cs_layout(h_kv, head_dim * 4 // 8, head_dim * 4 // 8, page_size=1)
    cu_k = torch.nn.functional.pad(seq_lens.to(torch.int64).cumsum(0), (1, 0)).to(torch.int32)
    return turbo_attn_int8_paged_varlen(
        q,
        kv_cache,
        block_table,
        cu_q,
        cu_k,
        num_kv_heads=h_kv,
        layout=layout,
        k_centroids=cent,
        v_centroids=cent,
        vq_mode_k=False,
        vq_mode_v=False,
        softmax_scale=1.0 / math.sqrt(head_dim),
        **kw,
    ).float()


def _errs(got, ref):
    d = (got - ref).abs()
    rel = ((got - ref).norm() / ref.norm()).item()
    return d.max().item(), d.mean().item(), rel


#: (id, head_dim, H_q, H_kv, seq_q, seq_kv, launch kwargs, hybrid, causal, window)
#: ``seq_kv`` > ``seq_q`` is a chunked continuation: the queries sit at the end
#: of a longer sequence, so the ALiBi distance and the mask both need the
#: absolute query position.
_CELLS = [
    ("d256-gqa6-prefill", 256, 24, 4, [96], [96], {}, False, True, -1),
    ("d256-gqa6-continuation", 256, 24, 4, [96], [96 + 1000], {}, False, True, -1),
    ("d256-mha", 256, 8, 8, [64], [64 + 500], {}, False, True, -1),
    ("d128-gqa4", 128, 16, 4, [80], [80 + 700], {}, False, True, -1),
    (
        "d128-gqa8-varlen",
        128,
        32,
        4,
        [200, 37, 5],
        [200 + 300, 37 + 900, 5 + 20],
        {},
        False,
        True,
        -1,
    ),
    ("d256-non-causal", 256, 24, 4, [64], [64 + 400], {}, False, False, -1),
    ("d256-window", 256, 24, 4, [96], [96 + 1500], {}, False, True, 256),
    ("d256-hybrid-fresh", 256, 24, 4, [96], [96 + 600], {}, True, True, -1),
    (
        "d256-split4",
        256,
        24,
        4,
        [8] * 3,
        [8 + 2000, 8 + 300, 8 + 4100],
        {"num_splits": 4},
        False,
        True,
        -1,
    ),
    (
        "d256-verify-tile",
        256,
        24,
        4,
        [8] * 3,
        [8 + 400, 8 + 90, 8 + 1000],
        {"num_splits": 4, "tile": VERIFY_TILE, "max_seqlen_k_bound": 1008},
        False,
        True,
        -1,
    ),
    (
        "d256-predecode",
        256,
        24,
        4,
        [160],
        [160 + 1800],
        {"tile": PREDEC_TILE, "max_seqlen_k_bound": 1960},
        False,
        True,
        -1,
    ),
    (
        "d128-predecode-window",
        128,
        16,
        4,
        [160],
        [160 + 1800],
        {"tile": PREDEC_TILE, "max_seqlen_k_bound": 1960},
        False,
        True,
        512,
    ),
]

_MODS = {
    "softcap": dict(softcap=CAP, alibi=False),
    "alibi": dict(softcap=0.0, alibi=True),
    "both": dict(softcap=CAP, alibi=True),
}


@pytest.mark.parametrize("mod", list(_MODS))
@pytest.mark.parametrize("cell", _CELLS, ids=[c[0] for c in _CELLS])
def test_modifier_matches_fp32_reference_within_the_int8_floor(cell, mod):
    name, head_dim, h_q, h_kv, seq_q, seq_kv, launch, hybrid, causal, wsl = cell
    device = torch.device("cuda")
    cent = KCENT.to(device)
    q, cu_q, kv_cache, block_table, seq_lens = _cell(
        41, seq_q, seq_kv, h_q, h_kv, device, head_dim=head_dim
    )
    q = (q.float() * Q_GAIN).to(torch.bfloat16)
    fresh = _fresh(q, cu_q, seq_lens, h_kv, device) if hybrid else None
    kv = _decoded_kv(kv_cache, block_table, seq_lens, h_kv, cent, head_dim)
    want = _MODS[mod]
    softcap = want["softcap"]
    slopes = _slopes(h_q, device) if want["alibi"] else None

    window = {} if wsl < 0 else {"window_size_left": wsl, "window_size_right": 0}
    run = dict(causal=causal, **window, **launch, **(fresh or {}))
    args = (q, kv_cache, block_table, seq_lens, cu_q, h_kv, cent, head_dim)

    ref_base = _reference(
        q, cu_q, kv, seq_lens, fresh, softcap=0.0, slopes=None, causal=causal, wsl=wsl
    )
    ref_mod = _reference(
        q, cu_q, kv, seq_lens, fresh, softcap=softcap, slopes=slopes, causal=causal, wsl=wsl
    )
    bite = ((ref_mod - ref_base).norm() / ref_base.norm()).item()
    assert bite > 0.02, f"{name}/{mod}: the modifier barely changes the reference ({bite:.4f})"

    got_base = _kernel(*args, **run)
    got_mod = _kernel(
        *args, softcap=softcap, alibi_slopes=slopes if slopes is not None else None, **run
    )
    assert torch.isfinite(got_mod).all()
    base_max, base_mean, base_rel = _errs(got_base, ref_base)
    mod_max, mod_mean, mod_rel = _errs(got_mod, ref_mod)
    print(
        f"[int8-mod] {name:<24} {mod:<8} bite={bite:.3f} "
        f"max={mod_max:.5f} mean={mod_mean:.6f} rel={mod_rel:.5f} | "
        f"no-modifier max={base_max:.5f} mean={base_mean:.6f} rel={base_rel:.5f}"
    )
    assert mod_rel <= FLOOR_SLACK * base_rel + ABS_SLACK, (
        f"{name}/{mod}: rel-L2 {mod_rel:.5f} exceeds {FLOOR_SLACK} x the no-modifier "
        f"error {base_rel:.5f} + {ABS_SLACK}"
    )
    # The modified kernel must not collapse onto the unmodified one.
    assert ((got_mod - got_base).norm() / got_base.norm()).item() > 0.5 * bite


def test_default_build_is_untouched_by_the_modifier_axes():
    "Tests modifier-specific builds and build-cache reuse."
    from tkv.kernels.cuda.prefill import turbo_attn_int8 as ni8

    base = ni8._module(256, 4, 4, DEFAULT_TILE)
    capped = ni8._module(256, 4, 4, {**DEFAULT_TILE, "softcap": 1})
    biased = ni8._module(256, 4, 4, {**DEFAULT_TILE, "alibi": 1})
    assert len({id(base), id(capped), id(biased)}) == 3
    assert ni8._module(256, 4, 4, {**DEFAULT_TILE, "softcap": 1}) is capped


def test_a_launch_must_agree_with_its_build():
    device = torch.device("cuda")
    cent = KCENT.to(device)
    q, cu_q, kv_cache, block_table, seq_lens = _cell(42, [32], [32 + 100], 24, 4, device)
    with pytest.raises(ValueError, match="alibi_slopes has"):
        _kernel(
            q,
            kv_cache,
            block_table,
            seq_lens,
            cu_q,
            4,
            cent,
            256,
            alibi_slopes=torch.ones(5, device=device),
        )
    with pytest.raises(ValueError, match="softcap must be"):
        _kernel(q, kv_cache, block_table, seq_lens, cu_q, 4, cent, 256, softcap=-1.0)


def test_a_tight_cap_flattens_attention_inside_the_accumulator_bound():
    "Tests tight soft-capping on long attention rows."
    device = torch.device("cuda")
    cent = KCENT.to(device)
    head_dim, h_q, h_kv = 256, 24, 4
    q, cu_q, kv_cache, block_table, seq_lens = _cell(
        43, [64], [64 + 6000], h_q, h_kv, device, head_dim=head_dim
    )
    q = (q.float() * Q_GAIN).to(torch.bfloat16)
    kv = _decoded_kv(kv_cache, block_table, seq_lens, h_kv, cent, head_dim)
    args = (q, kv_cache, block_table, seq_lens, cu_q, h_kv, cent, head_dim)
    cap = 0.5
    ref = _reference(q, cu_q, kv, seq_lens, None, softcap=cap, slopes=None, causal=True, wsl=-1)
    ref_base = _reference(
        q, cu_q, kv, seq_lens, None, softcap=0.0, slopes=None, causal=True, wsl=-1
    )
    got = _kernel(*args, softcap=cap)
    base_max, base_mean, base_rel = _errs(_kernel(*args), ref_base)
    mod_max, mod_mean, mod_rel = _errs(got, ref)
    print(
        f"[int8-mod] tight-cap-flat-6k softcap  max={mod_max:.5f} mean={mod_mean:.6f} "
        f"rel={mod_rel:.5f} | no-modifier max={base_max:.5f} mean={base_mean:.6f} rel={base_rel:.5f}"
    )
    assert torch.isfinite(got).all()
    assert mod_rel <= FLOOR_SLACK * base_rel + ABS_SLACK
