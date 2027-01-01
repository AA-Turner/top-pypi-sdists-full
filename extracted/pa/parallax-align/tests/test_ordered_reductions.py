"""Stable reductions across blocks and equal target runs."""
from unittest.mock import patch

import numpy as np
import pytest

torch = pytest.importorskip("torch")

from parallax import _host_arrays as host, prefilter as pf
from parallax._topk import BlockTopK
from test_device_workspace import _copies, _search


def require_host(name):
    if not hasattr(host.lib, name):
        pytest.skip('Optional array extension not built')


@pytest.mark.parametrize('order', ['pair', 'absolute', 'content'])
def test_every_prefix_matches_one_stable_sort(order):
    require_host('parallax_merge_lists')
    edge = np.array([0, 2**64-1, 1, 2**63, 0, 2**63, 1], np.uint64)
    hashes = [(edge, np.roll(edge, i)) for i in range(3)]
    starts = np.arange(3, dtype=np.int64) * len(edge)
    values = np.array([0., -0., -7., 1., 1.0000002, 1/128, -3/128, 1.e-37], np.float32)
    rng = np.random.default_rng(91)
    for k in (1, 7, 30, 101):
        acc = BlockTopK(k, starts if order == 'absolute' else None,
                        hashes if order == 'content' else None)
        seen = [[], [], []]

        def key(item):
            b, t, score = item
            if order == 'content':
                return (t < 0, -round(score, 6), *(x[max(t, 0)] for x in hashes[b]))
            if order == 'absolute':
                return t < 0, -score, starts[b] + t
            return t < 0, -score, b, t

        for block, width in ((1, 3), (0, 0), (2, 9), (1, 66)):
            ids = rng.integers(-1, len(edge), size=(3, width), dtype=np.int32)[:, ::-1]
            scores = rng.choice(values, ids.shape)[:, ::-1]
            scores[0] = 1.0
            ids[1] = -1
            before = ids.tobytes(), scores.tobytes()
            with patch.object(host, 'merge_lists', wraps=host.merge_lists) as native:
                acc.add(block, ids, scores)
                if width:
                    native.assert_called_once()
            assert before == (ids.tobytes(), scores.tobytes())
            for seq, t, s in zip(seen, ids, scores):
                seq.extend((block, int(j), float(v)) for j, v in zip(t, s))
            expected = [sorted(seq, key=key)[:k] for seq in seen]
            for i, dtype in enumerate((np.int32, np.int32, np.float32)):
                column = np.array([[x[i] for x in row] for row in expected], dtype)
                assert acc.best[i].tobytes() == column.tobytes()
        b, t = acc.result()
        assert np.all(b[t < 0] == -1)


def test_identifier_comparison_only_breaks_numeric_ties():
    require_host('parallax_rank_named_hits')
    labels = ['a\0b', 'a', 'β', 'a\0', 'e\u0301', 'é', '', 'β']
    columns = [labels, host.NameColumn(*host._encode_names_cached(labels[::-1]))]
    rng = np.random.default_rng(99)
    q, block, tid = [rng.integers(n, size=409, dtype=np.int32) for n in (6, 2, len(labels))]
    e = rng.choice([0., 1.e-300, 1.e-8], len(q))
    bits = rng.integers(2, size=len(q)).astype(np.float32)
    for k in (1, 17, len(q)):
        keep = host.rank_named_hits(q, block, tid, e, bits, columns, 6, k)
        expected = []
        for i in range(6):
            expected.extend(sorted(np.flatnonzero(q == i), key=lambda j: (
                e[j], -bits[j], columns[block[j]][tid[j]]))[:k])
        np.testing.assert_array_equal(keep, expected)
    with patch.object(host, 'lib', None):
        assert host.rank_named_hits(q, block, tid, e, bits, columns, 6, 1) is None
    block[0] = -1
    assert host.rank_named_hits(q, block, tid, e, bits, columns, 6, 1) is None


def test_profile_multiblock_complete_decimal_tier_and_digest_uniqueness():
    require_host('parallax_seed_rows')
    names = [['self', 'z', 'é', 'low'], ['a', 'late']]
    hashes = [np.array([[8, 3, 5, 9], [0, 0, 0, 1]], np.uint64),
              np.array([[3, 2], [0, 0]], np.uint64)]
    own = np.array([[8, 4], [0, 4]], np.uint64)
    q = np.array([0, 0, 0, 0, 0, 0, 1], np.int32)
    block = np.array([0, 0, 0, 0, 1, 1, 1], np.int32)
    target = np.array([0, 1, 2, 3, 0, 1, 0], np.int32)
    bits = np.array([70, 40, 39, 10, 40, 60, 1e30], np.float32)
    e = np.full(len(q), 1e-9)
    e[5] = np.nextafter(e[5], np.inf)
    rows, counts = host.profile_seed_rows(q, target, e, bits, hashes, own, 2, 1e-3, names, block)
    assert counts.tolist() == [2, -1]
    assert rows[0].tolist() == [5, 4]


@pytest.mark.parametrize('step', [1, 3])
@pytest.mark.parametrize('k', [2, 513, 601])
def test_posting_runs_expand_to_real_ids_and_keep_physical_frequencies(step, k):
    n = 579
    q, t = _copies(n, step)
    if not getattr(pf, '_RUN_EXPAND', None):
        pytest.skip('Native posting expansion not built')
    for df in (n-1, n):
        params = (*pf.choose_block_seed_params(t['t_aa'].numel())[:4], df)
        full = pf.build_block_seed_csr_cuda(t, 1 << 30, seed_params=params)
        tiled = pf.build_block_seed_csr_cuda(t, 1 << 30, seed_params=params, residue_tile=1700)
        tiled['shard_bytes'] = 1 << 29
        ids, score = _search(q, t, full, step, k)
        if df == n:
            assert (ids >= 0).sum() == min(n, k)
        else:
            assert 0 < int((ids >= 0).sum()) <= min(n, k)

        def check():
            got, value = _search(q, t, tiled, step, k)
            np.testing.assert_array_equal(got, ids)
            np.testing.assert_array_equal(value.view(np.uint32), score.view(np.uint32))

        with patch.object(pf, '_RUN_EXPAND', wraps=pf._RUN_EXPAND) as restore:
            check()
            restore.assert_called_once()
        with patch.object(pf, '_RUN_COPY', None):
            check()
        with patch.object(pf, '_RUN_EXPAND', side_effect=torch.cuda.OutOfMemoryError()):
            check()
    for i, column in enumerate(('t_aa', 't_3di', 't_bias'), 1):
        t[column][2*i*17 + 10] ^= 1
    smaller, head, _ = pf._posting_runs(t, tiled, 1, k)
    assert head.tolist() == [0, 2, 3, 4, 5, 6, 7, n]
    for key in ('t_aa', 't_3di', 't_bias'):
        assert torch.equal(smaller[key].view(-1, 17), t[key].view(-1, 17)[head[:-1]])
