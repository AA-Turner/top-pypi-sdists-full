"""Completing a profile seed tier must not depend on raw-E scan order."""
from types import SimpleNamespace

import numpy as np
import pytest

from parallax import _host_arrays as host, _iterative as it


def sample(monkeypatch):
    # One less-significant raw E-value still belongs to the same log tier.
    k = it.MAX_PROFILE_SEEDS
    n = k + 2
    e = np.full(n, 1e-9)
    e[-1] = np.nextafter(e[0], np.inf)
    bits = np.arange(n, 0, -1, dtype=np.float32)
    bits[-1] = n + 1
    want = [n-1] + list(range(k-1))
    h = (np.arange(1, n+1, dtype=np.uint64), np.zeros(n, np.uint64))
    blk = SimpleNamespace(block_id=0, t_offsets=np.arange(n+1, dtype=np.int64) * 5)
    monkeypatch.setattr(it, 'get_block_digests', lambda b: h)
    monkeypatch.setattr(it, 'set_rvq_conf_lut', lambda *args, **kw: None)
    return SimpleNamespace(blocks=[blk]), e, bits, want


@pytest.mark.parametrize('native', [False, True])
def test_same_log_tier_later_high_score(monkeypatch, native):
    idx, e, bits, want = sample(monkeypatch)
    if not native:
        monkeypatch.setattr(host, 'lib', None)
    elif not hasattr(host.lib, 'profile_seed_rows'):
        pytest.skip('Optional native selector not built')
    q = np.zeros(len(e), np.int32)
    t = np.arange(len(e), dtype=np.int32)
    query = np.zeros((2, 1), np.uint64)
    names = list(map(str, t))
    if native:
        rows, counts = host.profile_seed_rows(q, t, e, bits, it.get_block_digests(idx.blocks[0]),
                                              query, len(want), 1e-3, names)
        assert rows[0, :counts[0]].tolist() == want
    got = []
    def planned(selected, *args):
        got.extend(selected[0][1].tolist())
    monkeypatch.setattr(it, '_plan_protein_columns', planned)
    # Stop before alignment; the planner consumes these exact row ids.
    it.build_blastp_round_profiles_columnar(
        [0], ['query'], q, q, t, e, bits, None, (names,), len(want), None,
        np.array([0, 5]), None, None, None, None, None, None, None, None,
        idx, None, 1e-3, 2, None, None, query,
    )
    assert got == want


def test_same_log_tier_translated(monkeypatch):
    idx, e, bits, want = sample(monkeypatch)
    hits = [dict(sseqid=str(i), evalue=ev, bitscore=bs, loc_ti=i, block_id=0,
                 strand=1, sstart=1, send=5) for i, (ev, bs) in enumerate(zip(e, bits))]
    query = dict(q_names=['query'], s_offsets=np.array([0, 15, 30]),
                 q_aa=np.zeros(30, np.uint8), q_3di=np.zeros(30, np.uint8),
                 q_3di_prof=np.zeros((30, 20), np.int8), win_q_idx=np.array([1]),
                 win_q_off=np.array([0]), win_q_len=np.array([15]))
    class Planned(Exception):
        pass
    got = []
    def capture(boxes, *args, **kwargs):
        got.extend(box[3] for box in boxes[0])
        raise Planned
    monkeypatch.setattr(it, '_run_box_tracebacks_by_block', capture)
    with pytest.raises(Planned):
        it.build_blastx_round_profiles([0], [hits], len(want), [b''], query,
                                       None, None, None, None, idx, SimpleNamespace(),
                                       1e-3, 2, [[]], use_dense_prefilter=False)
    assert got == want
