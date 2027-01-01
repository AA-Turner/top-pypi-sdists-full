"""Checkpoint storage semantics and native dispatch without an accelerator."""

from __future__ import annotations
import json
import numpy as np
import pytest

from parallax import _cuda_runtime as driver, _native_encoder, _weights


def test_grouped_tensors_and_offset_views(tmp_path):
    torch = pytest.importorskip("torch")

    q = torch.arange(-128, 128, dtype=torch.int32).to(torch.int8).view(4, 64)
    s = torch.tensor((0.0625, 0.5, 1.0, 4.0, 2.0, 0.25, 0.125, 8.0), dtype=torch.float16).view(
        4, 2, 1
    )
    h = torch.tensor((1.0, 5.0, 7.0, 1000.0), dtype=torch.bfloat16)
    values = {"large": q, "signed": q[2:], "bf16": h, "raw": s.float()}
    entry = {
        "_format": "int8_group_v1",
        "group_size": 32,
        "weights": values,
        "scales": {"large": s, "signed": s[2:, 0, 0].contiguous().reshape(2, 1)},
    }
    file = tmp_path / "weights.pt"
    torch.save(entry, file)
    with file.open("rb") as f:
        A = _weights.Archive(f)
        assert set(A.weights) == set(values)
        for name, column in values.items():
            ref = column.float()
            if name == "large":
                ref = (ref.reshape(s.shape[0], -1, 32) * s).reshape(ref.shape)
            if name == "signed":
                ref = ref * entry["scales"][name]
            np.testing.assert_array_equal(A.floats(name), ref.numpy())
        with pytest.raises(ValueError):
            A.read(A.weights["large"], np.empty((63, 4), np.int8))


def test_decline_unmatched_weight_layout(tmp_path):
    torch = pytest.importorskip("torch")

    file = tmp_path / "test.pt"
    entry = {
        "_format": "int8_group_v1",
        "group_size": 32,
        "weights": {"w": torch.zeros((2, 64), dtype=torch.int8)},
        "scales": {"w": torch.ones((3, 2, 1), dtype=torch.float16)},
    }
    torch.save(entry, file)
    with file.open("rb") as f, pytest.raises(ValueError):
        _weights.Archive(f)
    entry["weights"]["w"] = entry["weights"]["w"].T
    entry["scales"].clear()
    torch.save(entry, file)
    with file.open("rb") as f, pytest.raises(ValueError):
        _weights.Archive(f)


def test_bfloat_round_to_nearest_even():
    torch = pytest.importorskip("torch")

    edges = (np.arange(1 << 16, dtype=np.uint32) << 16)[:, None]
    bits = edges | np.array([0, 1, 32767, 32768, 32769, 65535], np.uint32)
    x = bits.view(np.float32)
    finite = x[np.isfinite(x)]
    expected = torch.from_numpy(finite).bfloat16().view(torch.int16).numpy().view(np.uint16)
    np.testing.assert_array_equal(_weights.bf16(finite), expected)


def test_dispatch_leaves_other_devices_and_models_alone(tmp_path, monkeypatch):
    torch = pytest.importorskip("torch")
    from parallax._device import backend

    assert not driver.enabled("cpu")
    assert backend("cpu") is torch
    assert backend(torch.device("cuda:0")) is torch
    monkeypatch.setattr(driver, "device_count", lambda: 0)
    assert backend("cuda:0") is torch and backend("auto") is torch
    (tmp_path / "config.json").write_text(json.dumps(dict(arch="another_model")))
    assert not _native_encoder.supports(tmp_path)


def test_relative_table_complete_signed_intervals():
    import math

    values = np.arange(32, dtype=np.float32)[:, None]
    for n in (1, 63, 64, 65, 127, 128, 129, 385, 386, 2047):
        table, r = _native_encoder.build_bias(values, n, 128)

        def index(d):
            k = abs(d)
            return (16 if d > 0 else 0) + (
                k if k < 8 else min(15, 8 + int(8 * math.log(k / 8) / math.log(16)))
            )

        np.testing.assert_array_equal(table[0], [index(d) for d in range(-r, r + 1)])


def test_target_confidence_prefixes_carry_across_internal_vectors():
    from parallax.engine import _confidence_means
    from parallax.dp import _TCONF_SQRT_LUT

    lut = (_TCONF_SQRT_LUT.astype(np.float64) ** 2).astype(np.float32)
    lengths = np.zeros(2 * 65536 + 3, dtype=np.int64)
    lengths[3:8] = [1, 65535, 0, 5, 3 * 65536]
    lengths[-3:] = [0, 1, 7]
    bounds = np.r_[0, lengths.cumsum()]
    codes = np.random.default_rng(13).integers(256, size=bounds[-1], dtype=np.uint8)
    reference = np.empty(len(lengths), dtype=np.float64)
    for left in range(0, len(lengths), 65536):
        part = bounds[left:left + 65537]
        view = codes[part[0]:part[-1]]
        prefix = np.r_[0., np.cumsum(lut[(view >> 5) & 7], dtype=np.float64)]
        mean = np.diff(prefix[part - part[0]]) / np.maximum(1, np.diff(part))
        reference[left:left + len(mean)] = mean
    np.testing.assert_array_equal(_confidence_means(bounds, codes, lut), reference)


def test_encoder_reloads_only_the_original_weight_generation(tmp_path):
    import hashlib
    import os
    from parallax._weights import Generation

    f = tmp_path / "model"
    f.write_bytes(b"generation 1")
    reader = Generation(f)
    assert reader.read(lambda h: h.read()) == b"generation 1"
    assert reader.sha256 == hashlib.sha256(b"generation 1").hexdigest()
    assert reader.read(lambda h: h.read()) == b"generation 1"

    def replace(stream):
        new = tmp_path / "new"
        new.write_bytes(b"generation 2")
        os.replace(new, f)
        return stream.read()

    with pytest.raises(RuntimeError, match="Checkpoint"):
        reader.read(replace)
    with pytest.raises(RuntimeError, match="Checkpoint"):
        reader.read(lambda h: h.read())
    next_reader = Generation(f)
    assert next_reader.read(lambda h: h.read()) == b"generation 2"
    assert next_reader.sha256 == hashlib.sha256(b"generation 2").hexdigest()
    f.write_bytes(b"modified in place")
    with pytest.raises(RuntimeError, match="Checkpoint"):
        next_reader.read(lambda h: h.read())


def test_shrinking_live_columns_matches_complete_terminal_merge():
    from parallax._host_arrays import merge_profile_hits_fast, lib
    from parallax.modes import _terminal_storage

    if getattr(lib, "merge_profile_hits", None) is None:
        import pytest
        pytest.skip("Host extension not built")

    class Intervals:
        def native(self, own):
            return (
                np.array([0, 1, 1, 2], "i8"),
                np.array([[3, 7], [11, 15]], "u8"),
                np.array([0, 1, 3, 4], "i8"),
                np.array([[0, 10], [5, 9], [13, 20], [11, 16]], "i4"),
                np.array([0, .1, 5, .2], "f8"),
            )

    rng = np.random.default_rng(321)
    values = np.array([0., .1, np.nextafter(.1, .2), 1., 3., 10., 1e300, 1e301])
    active = np.array([-1, 0, 1, -1, 2], "i4")
    digests = [(np.arange(8, dtype="u8") + i, np.arange(8, dtype="u8") + i + 4) for i in (0, 8)]
    profile = {"refined_q": [1, 2, 4], "loci_by_ai": Intervals(), "self_dig_by_ai": None}
    for width in (4, 9):
        def rows(nq):
            q = np.repeat(np.arange(nq, dtype="i4"), 128)
            n = len(q)
            return (
                q, rng.integers(0, 2, n, dtype="i4"), rng.integers(0, 8, n, dtype="i4"),
                rng.choice(values, size=n), rng.integers(1, 8, n).astype("f4"),
                rng.integers(0, 25, (n, width), dtype="i4"), rng.integers(1, 13, n, dtype="i4"),
            )
        original = (rows(5), rows(5), rows(3))
        for limit in (.1, 10., 1e300):
            trimmed = tuple(_terminal_storage(x, limit, 3) for x in original)
            for k in (1, 16):
                def result(inputs):
                    out = merge_profile_hits_fast(*inputs, active, profile, digests, 3, 1e302, k)
                    assert out is not None
                    return [c[out[3] <= limit] for c in out]
                for a, b in zip(result(original), result(trimmed)):
                    np.testing.assert_array_equal(a, b)


def test_reloading_never_splits_a_window():
    from types import SimpleNamespace
    from parallax._native_encoder import _activation_rows, NativeEncoder, _ARENA_BYTES

    initial = 1 << 32
    cap = _activation_rows(initial, initial)
    assert _activation_rows(initial, initial * 2) == cap
    assert _activation_rows(initial, 0) == 0
    windows = [(0, 0, n, bytes(n), n) for n in (0, 1, 376, 385, 750, cap, 120, 400, 2)]
    for loss in (0, 1, 127, 128, 129, cap - 256, cap - 1, cap):
        limit = _activation_rows(initial, initial - loss * _ARENA_BYTES)
        state = SimpleNamespace(_batch_rows=limit)
        batches = list(NativeEncoder._batches(state, windows))
        assert [w for batch in batches for w in batch] == windows
        assert all(len(batch) == 1 or sum(len(w[3]) + 2 for w in batch) <= limit for batch in batches)
        assert limit % 128 == 0 and limit + loss <= cap


def test_mapped_selection_preserves_sparse_and_empty_intervals(tmp_path):
    from parallax._execution import _select_spans
    import numpy as np

    old = np.cumsum([0, 0, 1, 4, 0, 2, 97, 6, 4, 0, 0], dtype=np.int64)
    for dtype in (np.uint8, np.uint16, np.uint32):
        source = np.arange(old[-1], dtype=dtype)
        f = tmp_path / "source.npy"
        np.save(f, source)
        pieces = np.load(f, mmap_mode="r")
        for mask in ([], [1, 3, 4, 6, 8], list(range(len(old) - 1))):
            rows = np.asarray(mask, dtype=np.int64)
            new = np.zeros_like(old)
            new[rows + 1] = np.diff(old)[rows]
            np.cumsum(new, out=new)
            expected = np.array([x for r in rows for x in source[old[r]:old[r+1]]], dtype)
            for budget in (0, 1, 4, 16, 512):
                dest = np.full(new[-1], 255, dtype=dtype)
                for a, b in ((0, 4), (4, 7), (7, len(old) - 1)):
                    piece = pieces[old[a]:old[b]]
                    selection = rows[(a <= rows) & (rows < b)]
                    _select_spans(piece, dest, selection, old, new, old[a], budget)
                np.testing.assert_array_equal(dest, expected)
        np.testing.assert_array_equal(pieces, source)




def test_trace_readers_keep_complete_subjects_and_serial_ties():
    from types import SimpleNamespace
    from parallax._compact import TraceReaders, Chains
    from parallax._host_arrays import merge_translated_hits_fast, lib

    a = SimpleNamespace(names=["same", "other"], n_targets=2)
    b = SimpleNamespace(names=["same", "distinct"], n_targets=2)
    policy = TraceReaders([a, b], 1e-8, 0.001)
    t = np.array([0, 1, 1, 1, 1, 1], np.int32)
    si = np.array([0, 0, 1, 0, 2, 4], np.int32)
    ev = np.array([1, 1, 1e-8, 1, .001, 1.], np.float64)
    for subject in a, b:
        assert policy.requested(subject, si, t, ev, False).tolist() == [True, True, True, True, True, False]
        assert policy.requested(subject, si, t, ev, True).tolist() == [False, True, True, True, False, False]
        assert not len(policy.requested(subject, si[:0], t[:0], ev[:0], True))

    if getattr(lib, "merge_translated_hits", None) is None:
        import pytest
        pytest.skip("Host extension not installed")
    names = ["same", "same", "third", "fourth"]
    subject = SimpleNamespace(names=names, n_targets=len(names))
    active = [0, 2]
    digests = (np.arange(4, dtype=np.uint64), np.zeros(4, np.uint64))
    locus = dict(strand=0, s_lo=0, s_hi=70, seed_digests=set(), guarantor_floor=1e-9)
    profile = dict(loci_by_ai=[[locus], [dict(locus, seed_digests={(3, 0)})]], self_digs_by_ai=[set(), {(2, 0)}])
    rng = np.random.default_rng(317)
    sample = [0., 1e-8, .0005, .001, .004, .7, 9., 1e300, 1e302]
    def random_hits():
        return [(int(t), float(e), int(u), int(v)) for t, e, u, v in zip(
            rng.integers(0, 4, 48), rng.choice(sample, 48), rng.integers(0, 90, 48), rng.integers(0, 2, 48))]
    first = [[(0, .7, 10, 0)], random_hits(), random_hits()]
    refined = [[(1, 1e-8, 10, 0), (0, 1e-8, 10, 0)], random_hits()]

    def table(groups, final, plan):
        rows, scores, starts = [], [], [0]
        for q, batch in enumerate(groups):
            for t, e, u, strand in batch:
                rows.append([t, 2*q+strand, u, 20, 1, u, 0, 9, 0, 3, 4, 3, 1, 0, 0])
                scores.append([e, 3.])
            starts.append(len(rows))
        rows = np.asarray(rows, np.int32)
        scores = np.asarray(scores, np.float64)
        if plan is not None:
            wanted = plan.requested(subject, rows[:, 1], rows[:, 0], scores[:, 0], final)
            starts = np.r_[np.int64(0), np.cumsum(wanted)][starts]
            rows, scores = rows[wanted], scores[wanted]
        return Chains(subject, ['q']*len(groups), [120]*len(groups), np.asarray(starts, np.int64), rows, scores)

    def result(plan, limit):
        before = table(first, False, plan)
        after = table(refined, True, plan)
        out = merge_translated_hits_fast(before, before, after, active, profile, digests, 2, max(10., limit), 4, 8)
        assert out is not None
        keep = out.scores[:, 0] <= limit
        return out.rows[keep], out.scores[keep]

    for limit in (0., 1e-9, 2e-8, .001, 1e300):
        plan = TraceReaders([subject], limit, .001)
        expected = result(None, limit)
        for x, y in zip(expected, result(plan, limit)):
            np.testing.assert_array_equal(x, y)
        if limit == .001:
            assert expected[0][:2, 0].tolist() == [0, 1]
            # A naïve E-only filter reverses this exact name tie.
            plan.serial[id(subject)].fill(False)
            assert result(plan, limit)[0][:2, 0].tolist() == [1, 0]


def test_encoded_query_columns_live_unmodified_until_last_reader(tmp_path):
    from parallax._execution import QueryColumns

    source = {
        'bias': np.arange(105, dtype='i1').reshape(35, 3).T[:, ::-1],
        'mask': np.ones((3, 3), dtype=bool),
        'coords': np.arange(104, dtype='u1')[1:97].view(np.uint64),
        'salience': np.array(1., dtype='f8'),
        'profile': np.arange(434, dtype='f4').reshape(14, 31)[:, 1:17],
        'empty': np.empty((0, 3), dtype='>f8'),
    }
    path = tmp_path / 'encoded'
    bundle = QueryColumns(path, source)
    assert list(bundle.files) == list(source)
    try:
        QueryColumns(tmp_path / 'invalid', {'data': np.array([object()])})
    except TypeError:
        pass
    else:
        raise AssertionError('unsafe scratch serialization')
    first = {k: bundle[k] for k in source}
    second = {k: bundle[k] for k in source}
    for k, a in source.items():
        b = first[k]
        assert b.tobytes() == a.tobytes() and b.dtype == a.dtype and b.shape == a.shape
        assert b.flags.c_contiguous and b.flags.aligned
        b[...] = 0
        assert bundle[k].tobytes() == a.tobytes()
    del first, bundle
    for k, a in source.items():
        assert second[k].tobytes() == a.tobytes()


def test_consumed_protein_blocks_match_full_permutation():
    from unittest.mock import patch
    from parallax import _host_arrays
    from parallax.modes import _assemble_protein_blocks, _terminal_rows

    # Multiple physical rows with exactly the same identifier and score must
    # remain in input order, even across empty blocks and a quota boundary.
    labels = (('z', 'a', 'a', '🪸'), (), ('a', 'é', 'z'), ('a', 'a'))
    rng = np.random.default_rng(8123)
    limits = (0., .01, 1., 1e300)
    scores = np.asarray([0., .01, np.nextafter(.01, 1.), 1., 1e300, 1e301, 1e308])
    for width in (4, 9):
        parts = []
        ordinal = 0
        for block, names in enumerate(labels):
            q = np.repeat(np.array([0, 2, 5], 'i4'), len(names) * 2)
            t = np.tile(np.arange(len(names), dtype='i4'), 6)
            n = len(q)
            ev = rng.choice(scores, size=n)
            bits = rng.integers(1, 4, n).astype('f4')
            ev[::2] = 0
            bits[::2] = 3
            tb = np.arange(ordinal, ordinal+n*width, dtype='i4').reshape(n, width)
            ordinal += n*width
            segments = np.arange(n, dtype='i4')
            parts.append((block, (q, t, ev, bits, tb, segments, names)))
        rows = [(int(q), block, int(t), ev, bits, tb, length)
                for block, table in parts for q, t, ev, bits, tb, length in zip(*table[:6])]
        rows.sort(key=lambda r: (r[0], r[3], -r[4], labels[r[1]][r[2]]))
        for k in (1, 4, 512):
            expected = [item for q in range(6) for item in [r for r in rows if r[0] == q][:k]]
            for lib in (_host_arrays.lib, None):
                inputs = parts.copy()
                with patch.object(_host_arrays, 'lib', lib):
                    out = _assemble_protein_blocks(inputs, labels, 6, k)
                assert inputs == [] and out[7] is labels
                for col, values in zip(out[:7], zip(*expected)):
                    np.testing.assert_array_equal(col, values)
                for limit in limits:
                    take = _terminal_rows(out[3], limit, 3)
                    # The intentional binary64 censor at 1e300 can rescue
                    # an otherwise overflowing value only at that ceiling.
                    for e, live in zip(out[3].tolist(), take.tolist()):
                        assert live == (min(e, min(1e300, e * 3.)) <= limit)


def test_protein_staging_keeps_record_boundaries_and_all_fields():
    from parallax._execution import protein_chunks
    source = [('r%d' % j, 'A'*n) for j, n in enumerate((4, 7, 12, 1, 9))]
    events = []
    saved = []

    def encode(rows):
        names = [row[0] for row in rows]
        lens = np.array([len(row[1]) for row in rows], 'i4')
        off = np.r_[np.int64(0), np.cumsum(lens)]
        aa = np.arange(int(off[-1]), dtype='u1')
        windows = {'one': np.arange(len(rows), dtype='i8'), 'two': np.empty((0, 3), 'f4')}
        fields = (names, lens, off, aa, aa[::-1], aa.astype('f4'), None, None, windows, aa[:, None])
        saved.append(fields)
        events.append('encode')
        return fields

    seen = []
    def consume(fields, last):
        assert 'release' in events
        events.append('read')
        reference = saved.pop(0)
        seen.extend(fields[0])
        assert last == (seen == [r[0] for r in source])
        for x, y in zip(fields, reference):
            if isinstance(x, dict):
                assert x.keys() == y.keys()
                for name in x:
                    np.testing.assert_array_equal(x[name], y[name])
            elif y is None:
                assert x is None
            else:
                np.testing.assert_array_equal(x, y)

    protein_chunks(source, True, 11, encode, consume, lambda: events.append('release'))
    assert seen == [r[0] for r in source] and not saved
    assert events == ['encode'] * 3 + ['release'] + ['read'] * 3


def test_identical_protein_columns_require_identical_dense_and_sparse_operands():
    import numpy as np
    from parallax._execution import physical_protein_rows, shared_protein_columns

    names = ['one', 'void', 'two', 'one', 'other', 'void']
    sizes = np.array([3, 0, 3, 3, 1, 0], np.int32)
    starts = np.r_[np.int64(0), np.cumsum(sizes)]
    aa = np.array([4, 20, 9] * 3 + [18], np.uint8)
    rows = np.array([0, 0, 2, 2, 3, 3], np.int32)
    sub = dict(sub_q_idx=rows, sub_pooled=np.zeros((6, 4), np.float32),
               sub_conf=np.zeros(6, np.float32), sub_lens=np.array([2, 3]*3, np.int32))
    encoded = (names, sizes, starts, aa, aa.copy(), np.zeros(10, np.float32),
               np.zeros((10, 4), np.int8), np.zeros((6, 2), np.float32),
               sub, np.zeros((10, 2), np.int8))
    full, reverse = shared_protein_columns(encoded, False)
    assert reverse.tolist() == [0, 1, 0, 0, 2, 1]
    assert full[0] == ['one', 'void', 'other']
    assert full[2].tolist() == [0, 3, 3, 4]
    assert full[8]['sub_q_idx'].tolist() == [0, 0]
    assert full[8]['sub_lens'].tolist() == [2, 3]
    separated, back = shared_protein_columns(encoded, True)
    assert [separated[0][i] for i in back] == names
    assert back.tolist() == [0, 1, 2, 0, 3, 1]
    for k in (3, 4, 5, 6, 7, 9):
        x = encoded[k]
        row = 2 if k == 7 else 3
        previous = x[row].copy()
        x[row] = -0. if x.dtype.kind == 'f' else 1
        _, rev = shared_protein_columns(encoded, False)
        assert rev[0] != rev[2]
        x[row] = previous
    for k in ('sub_lens', 'sub_pooled', 'sub_conf'):
        x = sub[k]
        previous = x[3].copy()
        x[3] = -0. if x.dtype.kind == 'f' else 1
        _, rev = shared_protein_columns(encoded, False)
        assert rev[0] != rev[2]
        x[3] = previous
    idx = np.array([0, 0, 2, 2, 2], np.int32)
    q, row = physical_protein_rows(idx, len(full[0]), reverse)
    assert q.tolist() == [0, 0, 2, 2, 3, 3, 4, 4, 4]
    assert row.tolist() == [0, 1, 0, 1, 0, 1, 2, 3, 4]
    assert not any(len(v) for v in physical_protein_rows(idx[:0], len(full[0]), reverse))


def test_repaired_strands_keep_absolute_ids_without_copying_clean_rows():
    import numpy as np
    from parallax._iterative import _selected_strands

    rng = np.random.default_rng(301)
    offsets = np.array([0, 0, 2, 3, 8, 8, 12, 14, 16, 21, 21], np.int64)
    raw = rng.standard_normal((offsets[-1], 3)).astype('f4')
    raw[9] = [-0., 0., -0.]
    original = raw.tobytes()
    for rows in (set(), {0, 4, 9}, {1, 6, 9, 5}, {2}, set(range(len(offsets)-1))):
        starts, source = _selected_strands(offsets, rows)
        compact = raw[source]
        assert starts.shape == offsets.shape and starts[-1] == len(compact)
        for i in range(len(starts)-1):
            sl = slice(*starts[i:i+2])
            want = raw[offsets[i]:offsets[i+1]] if i in rows else raw[:0]
            assert compact[sl].tobytes() == want.tobytes()
            compact[sl] = -1
        assert raw.tobytes() == original


def test_reflection_cache_separates_all_dynamic_token_fields():
    from parallax._compact import Reflections

    fields = tuple(np.array(x, np.int32) for x in ([0, 1], [42, 42], [0, 1], [3, 3]))

    def generation():
        return dict(s_offsets=np.arange(0, 9, 4), q_aa=np.arange(8), q_3di=np.arange(8),
                    q_3di_prof=np.zeros((8, 20), np.int8),
                    _q_tok_p3=dict(q_z_i8=np.zeros((8, 64), np.int8),
                                   q_phi_u8=np.zeros(8, np.uint8), q_tok_bias_u8=np.zeros(8, np.uint8)))

    base = generation()
    z = np.zeros(8, dtype=np.float32)
    for name in ('q_z_i8', 'q_phi_u8', 'q_tok_bias_u8', 'bias', 'absent'):
        old = Reflections()
        old.run(lambda *_: (np.arange(2), np.arange(2) + 10), fields)
        current, bias = generation(), z.copy()
        if name == 'bias':
            bias[-1] = -0.
        elif name == 'absent':
            current.pop('_q_tok_p3')
        else:
            current['_q_tok_p3'][name].flat[-1] = 1
        old.refine([0], base, z, z, current, z, bias)
        evaluated = []

        def changed(si, *rest):
            evaluated.extend(si.tolist())
            return si + 2, si + 12

        a, b = old.run(changed, fields)
        both = name == 'absent'
        assert evaluated == ([0, 1] if both else [1]), name
        assert a.tolist() == ([2, 3] if both else [0, 3])
        assert b.tolist() == ([12, 13] if both else [10, 13])
