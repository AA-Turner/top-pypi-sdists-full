"""Numerical and lifetime tests for the driver-backed search primitives."""

from __future__ import annotations

import numpy as np
import pytest

from parallax import _cuda_runtime as cuda, _cuda_arrays as arrays
from parallax._device import send, fetch


@pytest.fixture(scope="module")
def dev():
    if not cuda.enabled(0):
        pytest.skip("Requires the native CUDA image on a supported card")
    return cuda.Address(0)


def test_posting_counts_widen_before_scan_and_copy_does_not_alias(dev):
    g = np.random.default_rng(921)
    for n in (0, 1, 31, 32, 33, 127, 255, 256, 257, 4097, 65536, 65537, 2219113):
        x = g.integers(0, 1 << 13, n, dtype=np.int32)
        a = send(x, dev)
        b = arrays.empty(n, dtype=np.int64, device=dev)
        duplicate = arrays.empty_like(a).copy_(a)
        assert np.array_equal(fetch(duplicate), x)
        duplicate.zero_()
        assert np.array_equal(fetch(a), x)
        arrays.cumsum(a, 0, dtype=np.int64, out=b)
        assert np.array_equal(fetch(b), np.cumsum(x, dtype=np.int64))
        c = arrays.zeros_like(b)
        c.add_(a)
        assert np.array_equal(fetch(c - 3), x.astype(np.int64) - 3)
        m = a > 2048
        m.logical_or_(c > 1024)
        a.masked_fill_(m, 0)
        assert np.array_equal(fetch(a), np.where(x > 1024, 0, x))
        a.cumsum_(0)
        assert np.array_equal(fetch(a), np.cumsum(np.where(x > 1024, 0, x), dtype=np.int32))


def test_row_permutations_preserve_shape_and_bytes(dev):
    g = np.random.default_rng(921)
    for dtype in (np.int8, np.uint8, np.float32, np.int32, np.int64):
        for width in (1, 20, 64):
            src = g.integers(0, 123, (339, width)).astype(dtype)
            ix = g.permutation(len(src))
            a = send(src, dev)
            p = send(ix, dev)
            b = a.index_select(0, p)
            assert np.array_equal(fetch(b), src[ix])
            assert np.array_equal(fetch(arrays.empty_like(b).scatter_(0, p, b)), src)
            assert np.array_equal(fetch(a[5:-2]), src[5:-2])
            assert fetch(a[1][0]) == src[1, 0]
            assert np.array_equal(fetch(a.reshape(-1).reshape(len(src), -1)), src)


def test_allocation_survives_the_last_read_on_a_different_stream(dev):
    g = np.random.default_rng(921)
    x = g.integers(0, 4096, 65537, dtype=np.int32)
    stream = cuda.Stream(dev)
    s = cuda.current_stream(dev)
    stream.wait_stream(s)
    with cuda.stream(stream):
        t = send(x, dev)
        t.cumsum_(0)
    s.wait_stream(stream)
    y = arrays.empty_like(t)
    y.copy_(t)
    del t
    assert np.array_equal(fetch(y), np.cumsum(x, dtype=np.int32))
    stream.synchronize()


def test_posting_merges_include_empty_slots_and_boundary_ties(dev):
    g = np.random.default_rng(921)
    for width in (1, 2, 7, 128, 250, 512, 521):
        matrix = g.integers(0, 21, (47, width * 3))
        merged = None
        for lo in range(0, 3 * width, width):
            part = matrix[:, lo : lo + width]
            selected = np.argsort(-part, axis=1, kind="stable").astype(np.int32)
            values = np.take_along_axis(part, selected, axis=1).astype(np.float32)
            selected[values == 0] = -1
            merged = arrays.merge_postings(merged, send(selected, dev), send(values, dev), lo)
        ids, scores = arrays.read_postings(merged, False)
        want = np.argsort(-matrix, axis=1, kind="stable")[:, :width]
        want[np.take_along_axis(matrix, want, axis=1) == 0] = -1
        assert np.array_equal(ids, want) and np.array_equal(
            scores, np.where(want >= 0, np.take_along_axis(matrix, want, axis=1), 0)
        )


def test_bias_predicate_matches_minimum_including_nonfinite_rows(dev):
    g = np.random.default_rng(921)
    for x in ([], [0.0], [-0.0, 1.0], [0.0, np.nan], [np.inf], [-1.0], [-np.inf], g.random(200001)):
        a = np.array(x, np.float32)
        assert arrays.all_nonnegative(send(a, dev)) == bool(len(a) and a.min() >= 0.0)


def test_products_agree_with_exact_integer_dots(dev):
    from parallax import _native_fold as native

    g = np.random.default_rng(66413)
    for m, n, k in (
        (1, 1, 8),
        (17, 73, 16),
        (127, 128, 24),
        (129, 127, 272),
        (256, 257, 1024),
        (417, 533, 272),
    ):
        x = g.integers(-51, 52, (m, k)).astype(np.float32)
        y = g.integers(-51, 52, (n, k)).astype(np.float32)
        z = native._product(send(x, dev), send(y, dev)).download()
        assert np.array_equal(
            z, (x.astype(np.float64) @ y.astype(np.float64).T).astype(np.float32)
        ), (m, n, k, z[0, 0])


def test_all_ranked_scores_across_partitions_and_digest_ties(dev):
    from parallax import _native_fold as native

    g = np.random.default_rng(66413)
    for n, k in [
        (1, 1),
        (32, 32),
        (127, 25),
        (128, 43),
        (129, 96),
        (255, 128),
        (256, 256),
        (257, 250),
        (309, 126),
        (511, 345),
        (512, 256),
        (514, 514),
        (1023, 613),
        (1613, 1),
        (2059, 128),
        (16905, 256),
    ]:
        m = 33
        mat = g.uniform(-1, 1, (m, n)).astype(np.float32)
        mat[:7] = 0
        mat[7:14] = g.integers(-9, 10, (7, n)) / 10.0
        mat[14:20] = g.normal(0.5, 1.0e-7, (6, n))
        mat[20:22] = g.uniform(-5.0, 5.0, (2, n))
        valid = np.ones(m, np.bool_)
        valid[-1] = False
        for rule in (None, g.permutation(n).astype(np.int32)):
            if rule is None:
                order = np.argsort(-mat, axis=1, kind="stable")[:, :k]
            else:
                order = np.lexsort(
                    (-np.broadcast_to(rule, (m, n)), -np.rint(mat.astype(np.float64) * 1.0e6)),
                    axis=1,
                )[:, :k]
            want = np.take_along_axis(mat, order, axis=1)
            order[-1] = -1
            want[-1] = -1.0e9
            for partitions in (1, 4):
                best = None, None
                step = (n + partitions - 1) // partitions
                for start in range(0, n, step):
                    sc = send(mat[:, start : start + step], dev)
                    best = native._choose(
                        sc,
                        k,
                        start,
                        best,
                        send(valid, dev),
                        None if rule is None else send(rule, dev),
                    )
                actual = best[0].download()
                values = best[1].download()
                assert np.array_equal(actual, order) and np.array_equal(values, want), (
                    n,
                    k,
                    partitions,
                    rule is not None,
                    np.argwhere(actual != order)[:5],
                )


def test_token_wave_borrows_resident_repair_vectors(dev):
    from parallax.dp import _TokV2WaveRunner

    x = np.arange(9 * 64, dtype=np.int32).astype(np.int8).reshape(-1, 64)
    z = send(x, dev)
    y = send(np.zeros((len(x), 20), np.int8), dev)
    t = dict(t_p3_vq=y, t_tok_pq4=y, t_tok_bias=y)
    meta = dict(
        exp_prof_lut=np.ones(256, np.float32),
        phi_t_lut8=np.zeros(8, np.float32),
        w_tok=1.0,
        kappa_over_denom=1.0,
        psi_tok=1.0,
    )
    for source in (x, z):
        q = {"q_3di_prof": y, "q_z_i8": source, "_tok_meta": meta}
        with _TokV2WaveRunner(q, t, dev, True, np.array([0, 9], np.int64)) as wave:
            assert wave.active
            assert np.array_equal(fetch(wave._raw_z), x)
            assert (wave._raw_z is z) == (source is z)
        assert wave._raw_z is None and wave._query_z is None
    assert np.array_equal(fetch(z), x)
    with pytest.raises(ValueError):
        send(z, dev, dtype=np.uint8)


def test_owner_is_not_inferred_from_card_availability(dev):
    from parallax._device import backend, select
    import torch

    assert select(str(dev)) is arrays
    assert backend(dev) is backend(cuda.Name(str(dev))) is arrays
    assert backend(str(dev)) is backend(dev.index) is torch
    data = np.arange(128, dtype=np.int32)
    with torch.cuda.stream(torch.cuda.Stream()):
        framework = send(data, str(dev))
        assert isinstance(framework, torch.Tensor)
        np.testing.assert_array_equal(fetch(framework), data)
    own = send(data, dev)
    assert isinstance(own, arrays.Buffer)
    np.testing.assert_array_equal(fetch(own), data)


def test_fold_moments_follow_digest_order_without_restarting():
    from types import SimpleNamespace
    from parallax import _iterative as it
    if not hasattr(it, "_fold_moments"):
        pytest.skip("Raw-space _fold_moments superseded by whitened-Stouffer _spherical.whitened in v1.4+")

    rng = np.random.default_rng(1994)
    for width in (16, 1024):
        blocks = []
        for b in range(3):
            gate = rng.uniform(.01, 1., 23).astype('f4')
            gate[:3] = [0., 1., np.nan]
            codes = rng.integers(0, 13, (23, width // 16), dtype='u1')
            cb = rng.normal(size=(width // 16, 13, 16)).astype('f4')
            if b == 0:
                cb[0, 0, 0] = np.nan
                cb[0, 1, 0] = np.inf
            blocks.append(SimpleNamespace(
                t_offsets=np.r_[0, np.cumsum(rng.integers(1, 65536, 23))],
                t_pq=codes if b != 2 else None, pq_centroids=cb,
                has_tok_store=b == 0, get_target_fold_gate=lambda c, g=gate: g,
            ))
        idx = SimpleNamespace(blocks=blocks)
        fm = SimpleNamespace(mu_raw_np=rng.normal(size=width).astype('f4'))
        num = np.array([0, 1, 17, 0, 41, 3, 32, 2, 5, 9, 31])
        off = np.r_[0, np.cumsum(num)]; n = off[-1]
        ids = rng.integers(0, 4, (n, 2), dtype='u8')
        ids[:, 0] += np.uint64(2**64-4)
        bi = rng.integers(0, 3, n, dtype='i4'); ti = rng.integers(0, 23, n, dtype='i4')
        w = rng.uniform(size=n)
        w[:9] = [0., np.nan, np.inf, -np.inf, 1e-9, 1e-12, 1., 1., .5]
        ids[6:9] = ids[6]; bi[6:9] = 1; ti[6:9] = [18, 21, 18]
        queries = rng.normal(size=(len(num), width)).astype('f4')
        queries[4, 0] = np.inf; queries[9] = 0.
        def compare(actual, expected):
            assert np.asarray(actual[0]).tobytes() == np.asarray(expected[0]).tobytes()
            assert np.asarray(actual[1:], dtype='f8').tobytes() == np.asarray(expected[1:], dtype='f8').tobytes()
        with np.errstate(invalid='ignore'):
            for scratch in (1, width * 8 * 3 * 7, width * 8 * 3 * n):
                values = it._fold_moments(idx, .75, width, off, ids, bi, ti, w, scratch)
                for i, (a, b) in enumerate(zip(off, off[1:])):
                    rows = [(tuple(ids[j]), bi[j], ti[j], w[j]) for j in range(a, b)]
                    inputs = queries[i], 193., .62
                    ref = it._spherical_fold_barycenter(*inputs, rows, idx, fm, .75, .12)
                    compare(it._fold_result(*inputs, fm, .75, .12, values, i), ref)


def test_three_paths_matches_prior_column_oracle():
    from unittest.mock import patch
    from parallax import _host_arrays as h

    rng = np.random.default_rng(3234)
    for n in (0, 1, 2, 5, 11, 64, 1237):
        examples = [np.zeros((3, n)), rng.integers(-3, 4, (3, n)).astype('f8'),
                    np.asfortranarray(rng.normal(size=(3, n))),
                    rng.normal(size=(n, 3)).T[:, ::-1]]
        if n:
            bad = examples[2].copy()
            bad[0, -1] = bad[2, 0] = np.nan
            examples.append(bad)
        for a in examples:
            for cost in (0., 2., np.sqrt(2.)):
                v, back = np.zeros(3), []
                for column in a.T:
                    best = np.argmax(v)
                    changed = v[best] - cost
                    stay = v >= changed
                    back.append(np.where(stay, np.arange(3), best))
                    v = np.where(stay, v, changed) + column
                p = np.argmax(v)
                score, path = v[p], []
                for row in reversed(back):
                    path.append(p)
                    p = row[p]
                result = h.three_paths(a, cost)
                with patch.object(h, 'lib', None):
                    legacy = h.three_paths(a, cost)
                for value, choice in (result, legacy):
                    np.testing.assert_equal(score, value)
                    np.testing.assert_array_equal(path[::-1], choice)


def test_add_vectors_preserves_order_and_rounding_across_windows():
    from parallax import _host_arrays as h
    from unittest.mock import patch

    rng = np.random.default_rng(1657)
    for width in (1, 2, 13, 128, 1024):
        rows = rng.integers(0, 7, size=193, dtype=np.int64)
        w = rng.normal(size=len(rows))
        valid = rng.random(len(rows)) > .25
        values = rng.normal(size=(len(rows), width))
        rows[:5] = 4
        w[:5] = [1., 1., 1., -(1+2.**-27), 1.]
        values[:5] = np.array([1e30, 1., -1e30, 1-2.**-27, 1.])[:, None]
        valid[:5] = True
        values[~valid] = np.nan
        expected = np.zeros((7, width))
        np.add.at(expected, rows[valid], w[valid, None] * values[valid])
        for step in (1, 4, 32, len(rows)):
            result = np.zeros_like(expected)
            for i in range(0, len(rows), step):
                sl = slice(i, i + step)
                h.add_vectors(result, rows[sl], valid[sl], w[sl], values[sl])
            np.testing.assert_array_equal(expected.view('u8'), result.view('u8'))
        result = np.zeros_like(expected)
        with patch.object(h, 'lib', None):
            h.add_vectors(result, rows, valid, w, values)
        np.testing.assert_array_equal(expected.view('u8'), result.view('u8'))
        result = np.zeros((width, len(expected))).T
        h.add_vectors(result, rows, valid, w, values)
        np.testing.assert_array_equal(expected, result)


def test_unique_pair_union_preserves_large_ordered_ids(dev):
    from parallax import _cuda_runtime as cuda, _stream

    hi = 2**31 - 1
    q = np.array([hi, hi, 1, 4, hi, hi, hi, 2, 2, 0], dtype=np.int32)
    t = np.array([0, 1, hi, 2, 12, 0, hi, 11, 11, 3], dtype=np.int32)
    exclude = np.array([(hi << 32), (hi << 32) | 12], dtype=np.uint64)
    for length in range(len(q)+1):
        for skip in (None, exclude, exclude[:0]):
            pairs = set(zip(q[:length], t[:length]))
            if skip is not None and len(skip):
                pairs -= {(hi, 0), (hi, 12)}
            left, right = _stream.unique_pairs(q[:length], t[:length], skip, cuda.Address(0))
            assert list(zip(left, right)) == sorted(pairs)


def test_sequence_trace_transports_the_exact_checkpoint_path(dev):
    """Compare full path fields, not just optimum or local scores."""
    from parallax import dp
    from parallax._cuda_runtime import Address
    from parallax._device import send

    original = dp._CUDA_LIB
    if not hasattr(original, "parallax_cuda_has_translated_walk"):
        pytest.skip("Translated walk superseded by packet_score in v1.4.1")
    assert original.parallax_cuda_has_translated_walk() == 1
    calls = []

    class Instrument:
        def __init__(self, translated):
            self.translated = translated

        def __getattr__(self, name):
            if not self.translated and name == 'parallax_cuda_has_translated_walk':
                raise AttributeError(name)
            return getattr(original, name)

        def parallax_cuda_fsw3_walk(self, *args):
            assert self.translated and args[29] == 3 and not args[28]
            calls.append(args[0])
            return original.parallax_cuda_fsw3_walk(*args)

    dev = Address(0)
    g = np.random.default_rng(771)
    table = g.integers(-8, 4, size=(20, 20)).astype(np.float32)
    np.fill_diagonal(table, 5.0)
    table[1, 0] = 5.0
    centered = g.standard_normal((4, 16, 20), dtype=np.float32)
    centered[:, 0] = 0
    structure = np.zeros_like(table)

    def compare(records, costs, mixed=False):
        q, t = zip(*records)
        n = len(q)
        idx = np.arange(n, dtype='i4')
        start = idx % 6
        qsize = np.array(list(map(len, q)), dtype='i4')
        qoff = np.cumsum([0, *(qsize + start)], dtype='i8')
        toff = np.cumsum([0, *map(len, t)], dtype='i8')
        qa = np.concatenate([np.pad(x, (offset, 0), constant_values=20)
                             for x, offset in zip(q, start)])
        ta = np.concatenate(t)
        qo = send(qoff, dev)
        qaa = send(qa, dev)
        zeros = send(np.zeros(len(qa), 'f4'), dev)
        query = dict(s_offsets=qo, q_aa=qaa, q_3di=qaa, q_alpha=zeros, q_bias=zeros)
        rv = g.integers(-32768, 32768, len(ta), dtype='i2') if mixed else np.zeros(len(ta), 'i2')
        target = dict(t_aa=send(ta, dev), t_3di=send(g.integers(0, 256, len(ta), dtype='u1'), dev),
                      t_rvq=send(rv, dev), t_offsets=send(toff, dev), t_bias=None)
        answers = []
        marker = len(calls)
        for enabled in (False, True):
            try:
                dp._CUDA_LIB = Instrument(enabled)
                answers.append(dp.fsw3_traceback_batch_cuda(
                    idx, idx, start, qsize, query, target, toff, centered, table, structure,
                    *costs, use_jnt=False, q_stride=3))
            finally:
                dp._CUDA_LIB = original
        np.testing.assert_array_equal(*answers)
        assert sum(calls[marker:]) == sum(len(a) <= 65536 and len(b) <= 4096 for a, b in records)
        return answers[-1]

    lengths = [0, 1, 2, 3, 4, 5, 31, 32, 33, 63, 64, 65, 127, 128, 129, 255, 256, 257, 513, 1025]
    rows = [(g.integers(0, 22, q, dtype='u1'), g.integers(0, 22, t, dtype='u1'))
            for q in lengths for t in lengths]
    for costs in ((0., 0., 0., 0.), (1., 1., .25, -1.), (4.5, .5, 1., -12.)):
        ans = compare(rows, costs, mixed=True)
        assert ans[:, 8].sum() > 0 and ans[:, 6].sum() > 0
        assert np.any(ans[:, 7] > ans[:, 8]) and np.any(ans[:, 4] == 0)
    def seq(n, a=0):
        return np.full(n, a, 'u1')

    huge = seq(65536, 20)
    huge[-1] = 0
    every = seq(8191, 20)
    every[::2] = 0
    far = seq(4096, 20)
    far[-1] = 0
    ans = compare([(huge, seq(3)), (seq(65537), seq(64)), (seq(95), seq(4097)),
                   (seq(12286), seq(4096)), (seq(12286), seq(4096, 1)),
                   (every, seq(4096)), (seq(5), far)], (32., 2., 0., -100.))
    assert tuple(ans[0]) == (65535, 65535, 0, 0, 1, 1, 0, 0, 0)
    assert ans[3, 5] == 4096 and ans[4, 6] == 4096
    assert ans[5, 8] == 4095 and ans[5, 7] == 4095
    assert ans[6, 2] == 4095


def test_exact_host_destination(dev):
    import numpy as np
    from parallax import _cuda_arrays as a
    if not a.cuda.is_available():
        import pytest
        pytest.skip('CUDA is unavailable')
    data = np.arange(96).reshape(12, 8).astype(np.float32)
    area = np.full((14, 8), -1, np.float32)
    src = a.upload(data, 'cuda:0')
    dst = area[1:-1]
    assert src.download(dst) is dst
    assert dst.tobytes() == data.tobytes()
    assert (area[[0,-1]] == -1).all()
    readonly = data.copy()
    readonly.flags.writeable = False
    for wrong in (readonly, data.view('i4'), data[:-1], data[:, ::-1], data.T.copy()):
        try:
            src.download(wrong)
        except ValueError:
            continue
        raise AssertionError('wrong host store accepted')
    empty = a.empty((0,8),device='cuda:0',dtype=np.float32)
    assert empty.download(dst[:0]).size == 0


def test_full_supports_float32_non_repeated_pattern(dev):
    from parallax import _cuda_arrays as cuda_arrays
    a = cuda_arrays.full((17,), 1.0, dtype=cuda_arrays.float32, device=dev)
    out = a.download()
    assert out.shape == (17,) and out.dtype == np.float32
    assert np.array_equal(out, np.full((17,), 1.0, dtype=np.float32))


def test_cpu_backend_device_has_type_and_staged_blocks_cpu(monkeypatch):
    """Mutant-killing regression test for Blocker #2: zero-torch _CpuBackend.device('cpu') must expose .type == 'cpu'."""
    import builtins
    from types import SimpleNamespace
    from parallax import _device, _stream

    real_import = builtins.__import__

    def _no_torch(name, *args, **kwargs):
        if name == "torch" or name.startswith("torch."):
            raise ImportError("torch blocked for zero-torch CPU test")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", _no_torch)
    xp = _device.backend("cpu")
    dev = xp.device("cpu")
    assert dev.type == "cpu"
    assert dev.index is None
    assert str(dev) == "cpu"
    assert not _device.driver.owns(dev)

    dummy_blk = SimpleNamespace(n_targets=1, _seed_store=lambda dev, models=None: None)
    dummy_idx = SimpleNamespace(blocks=[dummy_blk])
    staged = list(_stream.staged_blocks(dummy_idx, "cpu", models=None))
    assert len(staged) == 1 and staged[0][0] is dummy_blk and staged[0][1] is None
    from parallax.engine import ParallaxBlock
    fake_pb = ParallaxBlock.__new__(ParallaxBlock)
    fake_pb._gpu_dp = None
    fake_pb._gpu_dp_dev = None
    fake_pb._gpu_dp_tried = False
    assert fake_pb.get_gpu_dp("cpu") is None
