"""Storage order must never become a ranking criterion."""
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import pytest

torch = pytest.importorskip("torch")

from parallax import _compact, _host_arrays as host, _stream
from parallax._topk import BlockTopK
from parallax.engine import DEFAULT_OUTFMT_COLS, format_hit_line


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
    columns = [labels, labels[::-1]]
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


def test_seed_order_is_independent_of_physical_label_column():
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
    for cap in (2, 6):
        rows, counts = host.profile_seed_rows(q, target, e, bits, hashes, own, cap, 1e-3, names, block)
        flat, n = host.profile_seed_rows(q, target + block * 4, e, bits,
                                          np.hstack(hashes), own, cap, 1e-3, sum(names, []))
        np.testing.assert_array_equal(n, counts)
        assert counts[0] > 0 and counts[1] == -1
        np.testing.assert_array_equal(flat[0, :n[0]], rows[0, :counts[0]])
        assert 4 in rows[0, :counts[0]] and 1 not in rows[0, :counts[0]]


@pytest.mark.parametrize('widths', [(0, 0), (31, 12, 20), (30, 27, 11)])
def test_unique_compound_keys_retain_first_occurrences(widths):
    rng = np.random.default_rng(701)
    fields = [rng.integers(0, 1 << w, 1989, dtype=np.int32) for w in widths]
    for column in fields:
        column[2::3] = column[::3]
    keys = list(zip(*fields))
    first = {keys[i]: i for i in reversed(range(len(keys)))}
    expected = [first[k] for k in sorted(first)]
    for dev in (None, torch.device('cuda') if torch.cuda.is_available() else torch.device('cpu')):
        np.testing.assert_array_equal(_stream.unique_rows(fields, dev), expected)


def test_terminal_directory_preserves_identity_and_group_order(tmp_path):
    require_host('parallax_merge_lists')
    # Three distinct targets. The two with the same name tie on their
    # second hit, but the one in the later block wins on its first.
    tables = _compact.JoinedChains(2, 3)
    blocks = []
    for i, label in enumerate(('same', 'third', 'same')):
        subject = SimpleNamespace(block_id=i, global_t_offset=i, n_targets=1,
                                  names=[label], t_offsets=np.array([0, 100+i]))
        blocks.append(subject)
        scores = np.array([[1e-7, 8], [1e-4, 4]], np.float64)
        scores[0, 0] = (1e-6, 1e-5, 1e-8)[i]
        rows = np.zeros((2, 15), dtype=np.int32)
        rows[:, 1] = 2
        rows[:, 5] = np.array([1, 14]) + i
        rows[:, 6:] = [0, 6, 0, 2, 3, 3, 0, 0, 0]
        tables.add(_compact.Chains(subject, ['empty', 'ties'], [90, 90],
                                   np.array([0, 0, 2]), rows, scores))
    packed, = _compact.pack_final((tables,), blocks)
    assert list(tables) == list(packed)
    out = tmp_path / 'joined.tsv'
    with out.open('w') as f:
        written = packed.write_default(out, f, 1., 2)
    wanted = [tables.parts[2][1][0], tables.parts[0][1][0],
              tables.parts[2][1][1], tables.parts[0][1][1]]
    assert written == 4
    assert out.read_text().splitlines() == [format_hit_line(h, DEFAULT_OUTFMT_COLS) for h in wanted]
    for k in (-1, 0):
        with out.open('w') as f:
            assert packed.write_default(out, f, 1., k) is None
