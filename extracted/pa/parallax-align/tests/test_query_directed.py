"""Query-dependent storage must leave the identities, scores and order unchanged."""
import hashlib
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import pytest

torch = pytest.importorskip("torch")

from parallax import _execution as ex, _fold_manifold, _host_arrays as host
from parallax import _iterative, _stream, _summary, engine, prefilter as pf
from parallax.tables import BLOSUM62_NATS, MAT3DI_NATS
from test_device_workspace import _copies
from test_partition_execution import _db, _features, _ordered, _rows


def test_label_bytes_and_public_list(tmp_path):
    path = tmp_path / 'identifiers'
    for text in ('', 'a\n', 'abc\r\ndef\r\n', 'q\rx', 'α\nβ\u2028é\n', 'a\x00b\nx\ty\n',
                 '\n\n a\r\n b  \r c\r', 'a\n\nb\n', 'x\n\u2002y\u00a0\n', 'N' * 65537 + '\nx\n'):
        path.write_bytes(text.encode())
        with path.open() as f:
            expected = [name for line in f if (name := line.strip())]
        col = host.NameColumn.read(path)
        assert list(col) == expected and col[::-1] == expected[::-1]
        data, offsets = host._encode_names_cached(col, cache_it=True)
        raw, reference = host._encode_names_cached(expected)
        assert data == raw
        np.testing.assert_array_equal(offsets, reference)
        with pytest.raises(IndexError):
            _ = col[-len(col) - 1]
    path.write_bytes(b'a\xff\n')
    with pytest.raises(UnicodeDecodeError):
        host.NameColumn.read(path)
    index = _db(tmp_path / 'db', [_rows()])
    block, = index.blocks
    assert isinstance(host.target_names(block), host.NameColumn)
    assert type(block.names) is list and block.names is block.names
    block.names[0] = 'changed'
    assert host.target_names(block)[0] == 'changed'


def test_repeated_labels_must_not_short_circuit_byte_order(tmp_path):
    rows = [('A', b'x', 2), ('A', b'x', 1), ('Aa', b'x', 0), ('B', b'x', 3)]
    index = _db(tmp_path / 'db', [rows[:1], [], rows[1:]])
    sizes = np.ones(len(rows), np.int64)
    keys = np.zeros(len(rows), '>u8')
    for library in (host.lib, None):
        with patch.object(host, 'lib', library):
            assert ex._order(index.blocks, sizes, None, keys).tolist() == [1, 0, 2, 3]
    assert _features(ex.execution_index(index).blocks[0]) == _features(
        _db(tmp_path / 'sorted', [_ordered(rows)]).blocks[0])


def test_scope_is_restored_after_interruption():
    assert _stream.geometry.get() is None
    with _stream.query_plan():
        a = _stream.geometry.get()
        with pytest.raises(RuntimeError), _stream.query_plan():
            assert _stream.geometry.get() is not a
            raise RuntimeError('interrupted')
        assert _stream.geometry.get() is a
    assert _stream.geometry.get() is None


@pytest.mark.skipif(not torch.cuda.is_available(), reason='CUDA needed')
def test_two_word_order_uses_unsigned_ranks_and_stable_ties():
    hi = np.array([0, 2**64-1, 2**63, 0, 0, 2**63], np.uint64)
    lo = np.array([2**64-1, 0, 1, 0, 0, 2**64-1], np.uint64)
    dev = torch.device('cuda')
    expected = np.empty(len(hi), np.int32)
    expected[np.lexsort((lo, hi))] = np.arange(len(hi))[::-1]
    def compare():
        np.testing.assert_array_equal(_fold_manifold._digest_order(hi, lo, dev).cpu().numpy(), expected)
    compare()
    with patch.object(torch, 'argsort', side_effect=torch.cuda.OutOfMemoryError()):
        compare()


@pytest.mark.parametrize('ordered', [True, False])
def test_global_masks_digests_and_row_selection(tmp_path, monkeypatch, ordered):
    if not (torch.cuda.is_available() and pf._HAS_CUDA_CSR and _summary._keys and host.lib):
        pytest.skip('Native CUDA and host extensions required')
    rows = _rows() + [(str(n), b'\x03' * n, 2) for n in (127, 128, 129, 257, 5000)]
    if ordered:
        rows = _ordered(rows)
    path = tmp_path / 'db'
    original = _db(path, [rows[:2], [], rows[2:5], rows[5:]])
    limit = 256
    monkeypatch.setattr(ex, 'DEFAULT_BLOCK_AA_LIMIT', limit)
    expected = ex.execution_index(original)
    masks = expected.get_global_seed_ban_masks('cuda')
    assert all(x.any() for x in masks)
    with torch.cuda.stream(torch.cuda.Stream()):
        index = engine.ParallaxIndex(path)
        hashes, _, _ = _summary.summarize(index, 'cuda', ex._ranges, limit)
        assert hashes.tobytes() == b''.join(hashlib.blake2b(r[1], digest_size=8).digest() for r in rows)
        view = ex.execution_index(index, device='cuda')
        assert ex.execution_index(index) is view
        for a, b in zip(view._global_ban_masks, masks, strict=True):
            np.testing.assert_array_equal(a, b)
            assert not a.flags.writeable
        with _stream.query_plan():
            gen = _stream.staged_blocks(view, 'cuda', SimpleNamespace(runner=None))
            for (block, store), ref in zip(gen, expected.blocks, strict=True):
                assert store.counted[1] is view._global_ban_masks
                assert block.names == ref.names and _features(block) == _features(ref)
                for x, y in zip(_iterative.get_block_digests(block), _iterative.get_block_digests(ref), strict=True):
                    np.testing.assert_array_equal(x, y)
                if block.n_targets > 1:
                    take = np.arange(0, block.n_targets, 2)
                    packed, device = ex.selected_arrays(block, 'cuda', take)
                    with patch.object(host, 'lib', None):
                        fallback, _ = ex.selected_arrays(block, 'cuda', take)
                    for key in packed:
                        np.testing.assert_array_equal(packed[key], fallback[key])
                        np.testing.assert_array_equal(device[key].cpu().numpy().view(packed[key].dtype), packed[key])
                block.release_transient()
    with patch.object(_summary, '_collect', side_effect=torch.cuda.OutOfMemoryError()):
        other = ex.execution_index(engine.ParallaxIndex(path), device='cuda')
        assert other._global_ban_masks is None
        assert list(map(_features, other.blocks)) == list(map(_features, expected.blocks))


@pytest.mark.parametrize('step', [1, 3])
@pytest.mark.parametrize('channels', [(True, True), (True, False), (False, True)])
def test_window_projection_matches_all_postings_and_replay(step, channels):
    query, targets = _copies(31, step)
    if pf._MARK_QUERY is None:
        pytest.skip('Native rank support required')
    targets['t_aa'][17:51] = 21
    targets['t_3di'][34:85] = 31
    opt = (8, 199, 6, 181, 100)
    full = pf.build_block_seed_csr_cuda(targets, 1 << 30, seed_params=opt)
    plan = pf.build_block_seed_csr_cuda(targets, 1 << 30, seed_params=opt, residue_tile=51)
    idx = np.zeros(3, np.int32)
    starts = np.array([0, 1, 0], np.int32) * step
    windows = (idx, starts, 17 * step - starts)
    def search(csr):
        return pf.prefilter_unified_cuda(*windows, query, targets, csr, np.zeros((4, 16, 20), np.float32),
                                         BLOSUM62_NATS, MAT3DI_NATS, 31, 7, opt[-1], 0., *channels, *opt[:4], step)
    ids, scores = search(full)
    assert (ids >= 0).any()
    def compare(csr):
        match, values = search(csr)
        np.testing.assert_array_equal(match, ids)
        np.testing.assert_array_equal(values.view(np.uint32), scores.view(np.uint32))
    plan['shard_bytes'] = 1 << 27
    projected = pf._projected_csr(windows, query, targets, plan, channels, step, 7)
    assert projected is not None
    for i, name in enumerate(pf._TABLES):
        if channels[int(i >= 4)]:
            ranks = projected[name + '_p'].cpu().numpy().view(np.uint32)
            d = len(ranks) // 2
            assert np.array_equal(np.diff(ranks[d:]), [int(w).bit_count() for w in ranks[:d]])
        else:
            assert projected[name + '_t'].numel() == 0
    compare(projected)
    compare(plan)
    with patch.object(pf, '_projected_csr', side_effect=torch.cuda.OutOfMemoryError()):
        compare(plan)
    all_off = dict(plan, exclusions=[torch.ones_like(x) for x in plan['exclusions']])
    t, v = search(all_off)
    assert (t < 0).all() and not v.any()
