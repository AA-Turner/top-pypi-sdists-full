"Tests memoized int8 unit search and caching."

import time

import pytest
import torch

import tkv.kernels.cuda.prefill.turbo_attn_int8 as ni8


def _tables(bw, vq):
    g = torch.Generator().manual_seed(bw * 7 + int(vq))
    n = 4**bw if vq else 2**bw
    cent = torch.randn(n * 2 if vq else n, generator=g).float()
    if not vq:
        cent = cent.sort().values
    return cent


@pytest.mark.parametrize("vq", [False, True])
@pytest.mark.parametrize("bw", [2, 3, 4, 5, 6, 8])
def test_memo_matches_uncached_search(bw, vq):
    if vq and bw not in ni8.VQ2_BIT_WIDTHS:
        pytest.skip("not a served vq2 width")
    if bw not in ni8.BIT_WIDTHS:
        pytest.skip("not served")
    cent = _tables(bw, vq)
    ni8._unit_memo.clear()
    first = ni8.build_luts(cent, vq_mode=vq, bit_width=bw)
    again = ni8.build_luts(cent.clone(), vq_mode=vq, bit_width=bw)  # memo hit
    ni8._unit_memo.clear()
    # Reference: the raw search on the same (values, weights) build_luts used.
    ref_unit = ni8._search_int8_unit
    orig = ni8.best_int8_unit
    seen = []

    def spy(values, weights, *, steps=4096):
        v = values.detach().double().reshape(-1).cpu().contiguous()
        w = weights.double().reshape(-1).cpu().contiguous()
        u = ref_unit(v, w, steps)
        seen.append(u)
        return u

    ni8.best_int8_unit = spy
    try:
        ref = ni8.build_luts(cent, vq_mode=vq, bit_width=bw)
    finally:
        ni8.best_int8_unit = orig
    assert first[2] == again[2] == ref[2] == seen[0]
    assert torch.equal(first[0], ref[0]) and torch.equal(again[0], ref[0])


def test_distinct_inputs_do_not_collide_and_repeat_is_fast():
    ni8._unit_memo.clear()
    a, b = _tables(4, False), _tables(4, False) * 1.0001
    wa = ni8._cell_weights(a)
    wb = ni8._cell_weights(b)
    ua = ni8.best_int8_unit(a, wa)
    ub = ni8.best_int8_unit(b, wb)
    assert ua == ni8._search_int8_unit(a.double(), wa.double(), 4096)
    assert ub == ni8._search_int8_unit(b.double(), wb.double(), 4096)
    assert len(ni8._unit_memo) == 2
    t = time.perf_counter()
    for _ in range(34):
        ni8.best_int8_unit(a.clone(), wa.clone())
    assert time.perf_counter() - t < 0.05


@pytest.fixture
def disk(tmp_path, monkeypatch):
    monkeypatch.setattr(ni8, "_unit_disk_dir", lambda: tmp_path)
    ni8._unit_memo.clear()
    return tmp_path


def test_disk_cache_roundtrip_is_bit_identical(disk, monkeypatch):
    "Tests disk-cache roundtrip for int8 units."
    a = _tables(5, False)
    wa = ni8._cell_weights(a)
    first = ni8.best_int8_unit(a, wa)
    assert len(list(disk.glob("*.json"))) == 1
    ni8._unit_memo.clear()
    real = ni8._search_int8_unit

    def boom(*_a, **_k):
        raise AssertionError("searched despite a stored unit")

    monkeypatch.setattr(ni8, "_search_int8_unit", boom)
    assert ni8.best_int8_unit(a, wa) == first
    assert first == real(a.double(), wa.double(), 4096)


def test_corrupt_disk_entry_is_researched(disk):
    a = _tables(4, False)
    wa = ni8._cell_weights(a)
    key = (4096, a.double().numpy().tobytes(), wa.double().numpy().tobytes())
    ni8._unit_disk_path(key).write_text("{")
    assert ni8.best_int8_unit(a, wa) == ni8._search_int8_unit(a.double(), wa.double(), 4096)


def test_unwritable_disk_cache_still_answers(tmp_path, monkeypatch):
    blocker = tmp_path / "f"
    blocker.write_text("a file, so mkdir under it fails")
    monkeypatch.setattr(ni8, "_unit_disk_dir", lambda: blocker / "x")
    ni8._unit_memo.clear()
    a = _tables(4, False)
    wa = ni8._cell_weights(a)
    assert ni8.best_int8_unit(a, wa) == ni8._search_int8_unit(a.double(), wa.double(), 4096)
