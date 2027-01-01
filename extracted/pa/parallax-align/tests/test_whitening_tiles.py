"""Selected pairs on both sides of a canonical whitening tile boundary."""
import numpy as np
import pytest

torch = pytest.importorskip("torch")

from parallax import dp
from parallax._fold_manifold import UniversalFoldManifold
from parallax._host_arrays import fast_unique_int32_inverse


@pytest.mark.skipif(not torch.cuda.is_available(), reason='CUDA required')
@pytest.mark.parametrize('frames', [1, 3])
def test_whitening_stream_retains_all_sparse_evidence(frames):
    if not hasattr(dp._CUDA_LIB, 'parallax_cuda_fold_pairs'):
        pytest.skip('native pair scoring unavailable')
    rng = np.random.default_rng(63)
    n, d, m, k = 32769, 128, 8, 256
    model = UniversalFoldManifold.__new__(UniversalFoldManifold)
    model.dim, model.c_iso, model.sigma_rev = d, 1.25, 0.19
    model.mu_rev_cos, model.nu_mle = .03, 5.7
    g = torch.Generator(device='cuda').manual_seed(229)

    def normal(*shape):
        return torch.randn(shape, device='cuda', generator=g)

    dt = dict(U_r=normal(d, 16) / 10, mu_c=normal(d), d_r=normal(16), mu_raw=normal(d))
    model._dev_tensors = {str(dt['U_r'].device): dt}
    bg = dict(tpq_u8=torch.randint(0, k, (n,m), device='cuda', generator=g, dtype=torch.uint8),
              cb_flat=normal(m*k, d//m), m_off=torch.arange(m, device='cuda')[None, :]*k,
              r_T=normal(n).abs() + 20.)
    off = np.cumsum(np.r_[0, rng.integers(1, 1024, n)])
    pair_t = rng.permutation(np.r_[np.arange(n), 0, 25, n-1, 25, 99, n-1]).astype(np.int32)
    pair_q = rng.integers(0, 4, len(pair_t), dtype=np.int32)
    lengths = rng.integers(7, 2000, len(pair_t), dtype=np.int32)
    leading = (4,) if frames == 1 else (4, frames)
    wq = normal(*leading, d) / 10
    valid = torch.ones(leading, device='cuda', dtype=torch.bool)
    valid[-1] = False
    conf = rng.random(leading, dtype=np.float32)
    sub = None
    if frames == 1:
        sub = dict(sub_q_idx=np.array([1,1,3], np.int32), sub_lens=np.array([200,100,30]),
                   sub_conf=rng.random(3), sub_pooled=rng.normal(size=(3,d)).astype('f'))
    unique, inverse = fast_unique_int32_inverse(pair_t, max_val_hint=n)
    wt = torch.empty((n,d), device='cuda')
    for i in range(0, n, 32768):
        idx = torch.as_tensor(unique[i:i+32768], device='cuda', dtype=torch.long)
        codes = bg['tpq_u8'].index_select(0, idx).long()
        x = bg['cb_flat'][(codes + bg['m_off']).flatten()].view(len(idx),d) - dt['mu_c']
        proj = (x @ dt['U_r']) * dt['d_r']
        wt[i:i+32768] = (model.c_iso*x + proj @ dt['U_r'].T) / bg['r_T'][idx, None]
    want = model._score_sparse_device(wq, valid, wt, pair_q, inverse, lengths,
                                      np.diff(off)[unique], conf, .69, sub)
    got, table, mapping = model._pair_targets(wq, valid, bg, dt, pair_q, pair_t, lengths,
                                              off, conf, .69, sub)
    assert got is not None and want is not None and table is mapping is None
    assert np.isfinite(got).all() and got.tobytes() == want.tobytes()
