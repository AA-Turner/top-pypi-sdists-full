"""Differential checks for both storage orders of the token tables."""
from unittest.mock import patch

import numpy as np
import pytest

torch = pytest.importorskip("torch")

from parallax import dp
from parallax._tok_manifold import load_default_token_manifold
from parallax.tables import BLOSUM62_NATS, MAT3DI_NATS


@pytest.mark.parametrize('device', ['cpu', 'cuda'])
def test_query_projection_keeps_full_direction_bytes(device):
    if device == 'cuda' and not torch.cuda.is_available():
        pytest.skip('CUDA unavailable')
    tm = load_default_token_manifold()
    g = torch.Generator().manual_seed(271)
    for n in (0, 1, 39):
        x = torch.randn(2, n, tm.W_tok.shape[0], generator=g).to(device)
        a = torch.randint(0, 22, (2, n), generator=g).to(device)
        p = torch.softmax(torch.randn(2, n, 20, generator=g), -1).to(device)
        vq, pq, directions = tm.project_batch_on_device(x, p, a)
        b, c, q = tm.project_batch_on_device(x, p, a, need_target_codes=False)
        assert b is c is None and torch.equal(directions, q)
        v, r, z = tm.project_batch_on_device(x, p, a, need_query_z_i8=False)
        assert z is None and torch.equal(vq, v) and torch.equal(pq, r)


def test_packed_path_fields_and_inactive_rows():
    # Force both diagonal carry bits and the maximum representable partial
    # displacement. Row 1 is deliberately not consumed.
    records = np.array([[4095*4097, 0, 16 + (4096 << 5)], [-1, 0, 0],
                        [4095*4097, 4095 + (4095 << 12) + (1 << 24), 2 << 18],
                        [0, 0, 0]], np.int32)
    path = np.full((4, 9), -7, np.int32)
    dp._reuse_walk(records, path, np.array([2, 0, 3]))
    np.testing.assert_array_equal(path, [[0, 4095, 0, 4095, 4096, 4096, 0, 0, 0],
                                         [-7] * 9,
                                         [0, 4095, 0, 4095, 8191, 0, 1, 2, 0],
                                         [0] * 9])


@pytest.mark.parametrize('stride', [1, 3])
def test_packet_and_row_major_are_identical_on_nondefault_stream(stride):
    if not torch.cuda.is_available() or not hasattr(dp._CUDA_LIB, 'parallax_cuda_score_witness'):
        pytest.skip('native token kernel unavailable')
    dev = torch.device('cuda', torch.cuda.current_device())
    rng = np.random.default_rng(392)
    tm = load_default_token_manifold()
    with torch.cuda.stream(torch.cuda.Stream(device=dev)):
        def code(n, upper=20):
            return rng.integers(0, upper, n, dtype=np.uint8)

        qo = np.cumsum([0, 261, 4100, 645, 4101], dtype=np.int64)
        to = np.cumsum([0, 4097, 249, 4096, 71], dtype=np.int64)
        n, m = int(qo[-1]), int(to[-1])
        aa = code(n, 22)
        t = code(m, 22)
        # One complete 4096-column identity path and genuine mixed spans.
        aa[qo[1]:qo[2]] = t[to[2]:to[3]] = 0
        confidence = rng.random(n, dtype=np.float32)
        alpha = confidence.copy()
        alpha[qo[1]:qo[2]] = 0
        z = rng.integers(-127, 128, (n, 64), dtype=np.int8)
        qt = tm.build_query_buffers(qo, aa, confidence, z, 0.71, q_stride=stride)
        q = dict(s_offsets=qo, q_aa=aa, q_3di=code(n), q_alpha=alpha,
                 q_bias=rng.random(n, dtype=np.float32),
                 q_3di_prof=rng.integers(-90, 30, (n, 20), dtype=np.int8))
        y = dict(t_offsets=to, t_aa=t, t_3di=code(m, 256), t_bias=code(m),
                 t_rvq=rng.integers(-32768, 32768, m, dtype=np.int16),
                 t_p3_vq=code(m, 256), t_tok_pq4=rng.integers(-2**31, 2**31, m, dtype=np.int32),
                 t_tok_bias=code(m))
        q, y = ({k: torch.from_numpy(a).to(dev) for k, a in data.items()} for data in (q, y))
        tm.attach_to_q_gpu(q, qt, dev)
        rvq = np.zeros((4, 16, 20), np.float32)
        s = np.array([2, 0, 3, 1, 2, 0, 3], np.int32)
        label = np.array([0, 3, 1, 2, 2, 1, 3], np.int32)
        offset = np.arange(len(s), dtype=np.int32) % 4
        length = np.array([421, 191, 4097, 4096, 131, 127, 192], np.int32)
        tables = rvq, BLOSUM62_NATS, MAT3DI_NATS
        step = (2.4, .33, 3.21, -13.)
        fields = s, label, offset, length, q, y

        def score(rev, **kw):
            return dp.fsw3_dual_score_batch_cuda(*fields, *tables, 4., .7, 4.1, -13.,
                                                  rev, True, stride, t_offsets_cpu=to,
                                                  go_j=step[0], ge_j=step[1], fs_j=step[2], **kw)

        def trace(**kw):
            return dp.fsw3_traceback_batch_cuda(*fields, to, *tables, *step, True, stride, **kw)

        def columns():
            left = (offset + 7) % 11
            number = (np.diff(to)[label] - left - 3).astype(np.int32)
            output = dp.fsw3_trace_box_columns_batch_cuda(*fields[:4], left, number, q, y,
                                                         *tables, *step, stride)
            assert output is not None
            start, count, iq, it = output
            return [np.stack((iq[p:p+n], it[p:p+n])) for p, n in zip(start, count)]

        # Expose exactly the symbols of a library without the packet ABI.
        backend = dp._CUDA_LIB

        class RowMajor:
            def __getattr__(self, name):
                if name in ('parallax_cuda_profile_packets', 'parallax_cuda_query_groups',
                            'parallax_cuda_has_column_tape', 'parallax_cuda_direct_profiles'):
                    raise AttributeError(name)
                return getattr(backend, name)

        with patch.object(dp, '_CUDA_LIB', RowMajor()):
            reference = score(False), score(True), trace(), columns()
        _, sms = dp._get_cuda_l2_sm(dev.index)
        rec = np.empty((len(s), 3), np.int32)
        # Model a cache that requires several waves, including a sparse query.
        with patch.object(dp, '_get_cuda_l2_sm', return_value=(4101*256*4, sms)):
            forward, reverse = score(False, witness=rec), score(True)
            for got, expected in zip(forward+reverse, reference[0]+reference[1]):
                assert got.tobytes() == expected.tobytes()
            if stride == 1:
                np.testing.assert_array_equal(rec[:, 0] >= 0,
                                              (np.diff(to)[label] <= 4096) & (length <= 4096))
                np.testing.assert_array_equal(trace(witness=rec), reference[2])
                assert reference[2][3].tolist() == [0, 4095, 0, 4095, 4096, 4096, 0, 0, 0]
            else:
                assert np.all(rec[:, 0] == -1)
            np.testing.assert_array_equal(trace(), reference[2])
            for got, expected in zip(columns(), reference[3]):
                np.testing.assert_array_equal(got, expected)
