# SPDX-License-Identifier: Apache-2.0
"""Replay the compact verify candidate directly, independent of which arm wins at boot."""

import random

import pytest
import torch

from tkv.kernels.cuda.prefill import split_scratch
from tkv.kernels.loaders.importance_ring import ARBITRARY_RING_W, ImportanceRing
from tkv.kernels.loaders.ring import MAP, S8Ring

pytestmark = pytest.mark.skipif(not torch.cuda.is_available(), reason="needs a GPU")


def _stage_ring(layer, table, length, comb, stale):
    """Keep a logical owner list independent of the physical lookup used by CUDA."""
    fields = layer.loader_fields()
    assert fields["ring_w"] == (ARBITRARY_RING_W if comb else 128)
    tag = torch.zeros_like(fields["ring_tag"], device="cpu")
    rows = fields["ring_entries"]
    tag[rows : rows + MAP].fill_(-1)
    owner = torch.full((table.numel() * 128,), -1, dtype=torch.long)
    last = (length - 1) // 16
    capacity = rows // 16
    if comb:
        chunks = sorted(
            {0, last, last // 2, last // 4, max(0, last - 1), min(3, last), last * 3 // 4}
        )
    else:
        chunks = range(max(0, last + 1 - capacity), last + 1)
    locations = random.Random(89).sample(range(capacity), len(chunks))
    for j, (chunk, loc) in enumerate(zip(chunks, locations, strict=True)):
        for pos in range(16 * chunk, min(length, 16 * chunk + 16)):
            slot = int(table[pos // 128]) * 128 + pos % 128
            key = (slot // 16) % MAP
            tag[rows + key] = loc
            if comb:
                bit = key % 32
                tag[rows + MAP + key // 32] |= 1 << bit if bit < 31 else -(1 << bit)
            idx = loc * 16 + slot % 16
            # A mapped chunk can still contain a stale tag. Poison those slots.
            hole = stale and j % 2 == 0 and pos % 5 == 2
            tag[idx] = slot + 1 + (16 if hole else 0)
            if not hole and (comb or pos >= length - 128):
                owner[pos] = idx
    fields["ring_tag"].copy_(tag)
    layer.q.random_(-127, 128)
    layer.s.fill_(float("nan"))
    ids = owner[owner >= 0].cuda()
    layer.s[:, ids] = torch.rand((2, ids.numel(), 2), device="cuda") * 0.006 + 0.003
    return owner.cuda()


def _reference(q, code, norms, lut, owner, layer, length):
    """Integer dots in FP32 with unsigned probability quantization per 64-token tile."""
    tokens, heads, dim = q.shape
    group = heads // 2
    size = owner.numel()
    splits = size // 64
    pos = torch.arange(size, device=q.device)
    hit = owner >= 0
    qi = q.float().view(tokens, 2, group, dim).transpose(0, 1).reshape(2, tokens * group, dim)
    qs = qi.abs().amax(-1, keepdim=True).clamp_min(1e-20) / 127
    qi = (qi / qs).round()

    def unpack(j, unit):
        v = lut[j].view(256, 2)[code[:, j].long()].reshape(size, 2, dim)
        scale = norms[:, j].float() * unit
        if layer is not None:
            ids = owner.clamp_min(0)
            v = torch.where(hit[:, None, None], layer.q[j, ids], v)
            scale = torch.where(hit[:, None], layer.s[j, ids], scale)
        scale = torch.where(pos[:, None] < length, scale, 0.0)
        return v.transpose(0, 1).float(), scale.T[:, None, :]

    ki, ks = unpack(0, 0.004)
    vi, vs = unpack(1, 0.007)
    z = (qi @ ki.transpose(-1, -2)) * (qs * dim**-0.5) * ks
    limit = length - tokens + torch.arange(tokens * group, device=q.device) // group
    z = z.masked_fill(pos > limit[:, None], -torch.inf).view(2, tokens * group, splits, 64)
    peak = z.amax(-1, keepdim=True)
    p = torch.exp(z - peak.nan_to_num(neginf=0.0))
    weighted = p * vs.reshape(2, 1, splits, 64)
    ps = weighted.amax(-1, keepdim=True).clamp_min(1e-20) / 255
    pi = (weighted / ps).round()
    av = pi.transpose(1, 2) @ vi.reshape(2, splits, 64, dim)
    factor = torch.exp(peak - peak.amax(-2, keepdim=True))
    y = (av.transpose(1, 2) * (ps * factor)).sum(-2) / (p.sum(-1, keepdim=True) * factor).sum(-2)
    return y.reshape(2, tokens, group, dim).transpose(0, 1).reshape_as(q).bfloat16()


@pytest.fixture
def capture_stream():
    precision = torch.get_float32_matmul_precision()
    split_scratch.release_split_scratch()
    try:
        torch.set_float32_matmul_precision("highest")
        with (
            torch.random.fork_rng(devices=[torch.cuda.current_device()]),
            torch.cuda.stream(torch.cuda.Stream()),
        ):
            torch.random.default_generator.manual_seed(89)
            torch.cuda.manual_seed(89)
            yield
    finally:
        split_scratch.release_split_scratch()
        torch.set_float32_matmul_precision(precision)


@pytest.mark.usefixtures("capture_stream")
@pytest.mark.parametrize("tokens", [8, 16])
@pytest.mark.parametrize("dim", [128, 256])
@pytest.mark.parametrize("page,policy", [(4, None), (128, "fifo"), (128, "comb")])
def test_compact_verify_replay(tokens, dim, page, policy):
    from tkv.kernels.cuda.prefill import compact_verify

    splits = 32
    size = 64 * splits
    heads = 4096 // dim
    layer = None
    if policy:
        ring = (ImportanceRing if policy == "comb" else S8Ring).with_lanes(
            w=128, lanes=1, device="cuda"
        )
        layer = ring.layer(2, dim, "cuda")
    stride = 2 * dim + (16 if page == 4 else 8)
    # Qwen4 uses interleaved layers. Poison the other layers so a packed
    # page address cannot silently pass. Keep T16 as the packed control.
    layers = 10 if tokens == 8 else 1
    cache = torch.full((size // page, layers, page, stride), 255, dtype=torch.uint8, device="cuda")[
        :, -1
    ]
    idx = torch.empty((1, size // page), dtype=torch.int32, device="cuda")
    cu_k = torch.zeros(2, device="cuda", dtype=torch.int32)
    q = torch.empty((tokens, heads, dim), device="cuda", dtype=torch.bfloat16)
    lut = torch.randint(-127, 128, (2, 512), device="cuda", dtype=torch.int8)
    out = torch.empty_like(q)
    specs = dict(
        num_splits=splits, num_tokens=tokens, num_heads=heads, head_dim=dim, device=q.device
    )
    split_scratch.reserve_split_scratch(**specs)
    scratch = split_scratch.get_split_scratch(**specs, fill=False)
    kt, vt = lut.view(torch.int16).unbind(0)

    def step():
        result = compact_verify.run(
            q,
            cache,
            idx,
            cu_k,
            kt=kt,
            vt=vt,
            k_unit=0.004,
            v_unit=0.007,
            scale=dim**-0.5,
            ring=layer,
            splits=splits,
            out=out,
        )
        assert result.data_ptr() == out.data_ptr()

    for length in (size, 901, tokens, 65, 127, 128, 129, size - 1):
        cu_k[1] = length
        table = torch.randperm(size // page)
        idx[0].copy_(table)
        idx[:, (length + page - 1) // page :].fill_(-1)
        if layer is None:
            owner = torch.full((size,), -1, device="cuda", dtype=torch.long)
        else:
            owner = _stage_ring(layer, table, length, policy == "comb", stale=length == 901)
        code = torch.randint(256, (size, 2, 2, dim // 2), device="cuda", dtype=torch.uint8)
        norms = torch.empty((size, 2, 2), device="cuda", dtype=torch.bfloat16).uniform_(0.6, 1.9)
        # A fallback read at a retained token must fail the numerical comparison.
        norms[(torch.arange(size, device="cuda") >= length) | (owner >= 0)] = float("nan")
        pages = table.cuda()
        c = code.view(-1, page, 2 * dim)
        nrm = norms.view(torch.uint8).view(-1, page, 8)
        if page == 4:
            cache[pages, :, : 2 * dim] = c
            cache[pages, :, 2 * dim : 2 * dim + 8] = nrm
        else:
            cache.flatten(1)[pages] = torch.cat((c.flatten(1), nrm.flatten(1)), dim=1)
        q.normal_(0, 0.45)
        if length == size:
            step()
            graph = torch.cuda.CUDAGraph()
            with torch.cuda.graph(graph, stream=torch.cuda.current_stream()):
                step()
        for tensor in (*scratch, out):
            tensor.fill_(float("nan"))
        graph.replay()
        expected = _reference(q, code, norms, lut, owner, layer, length).float()
        # BF16 rounding and near-ties in quantized probabilities can differ by one bin.
        err = (
            (expected - out.float()).norm(dim=-1) / expected.norm(dim=-1).clamp_min(1e-12)
        ).amax()
        assert float(err) < 0.006, (length, err)
