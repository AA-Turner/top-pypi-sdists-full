"""Check the native compact union against a stable exhaustive target table."""
import numpy as np
import pytest
from parallax import _host_arrays as host


def oracle(ids, scores, source, scale, origin, m, digs):
    h0, h1 = digs
    k = ids.shape[1]
    oi = np.full((m,k), -1, dtype='i4')
    os = np.full((m,k), -1e9, dtype='f4')
    for q in range(m):
        seen = {}
        for s in range(q, len(scale), m):
            r = source[s]
            if r < 0:
                continue
            values = origin + np.maximum(0., scores[r] - origin) * scale[s]
            for t,v in zip(ids[r], values):
                if t >= 0 and (t not in seen or v > seen[t]):
                    seen[t] = v
        labels = sorted(seen, key=lambda t: (-round(float(seen[t])*1e6), h0[t], h1[t], t))[:k]
        oi[q,:len(labels)] = labels
        os[q,:len(labels)] = [seen[t] for t in labels]
    return oi, os


def sample(m, n, k, slots, seed):
    random = np.random.default_rng(seed)
    rows = max(1, (slots*m)//2)
    ids = random.integers(-1, n, size=(rows,k), dtype='i4')
    scores = random.normal(size=ids.shape).astype('f4')
    # Exact ties, adjacent representable values and distinct unrounded
    # scores with the same rounded key.
    scores[:, ::3] = np.float32(.125)
    scores[:, 1::5] = np.nextafter(np.float32(.125), np.float32(.25))
    scores[:, 2::7] = np.float32(.1250004)
    source = random.integers(-1, rows, size=slots*m, dtype='i8')
    scale = random.random(slots*m).astype('f4')
    scale[:m] = 1
    source[::m] = -1
    origin = -.10000007
    digs = tuple(random.integers(0, 4, size=n, dtype='u8') for _ in range(2))
    digs[0][::7] |= np.uint64(1<<63)
    return ids, scores, source, scale, origin, m, digs


@pytest.mark.parametrize('args', [(2,1,1,2,0),(17,257,256,17,1),(33,11,7,9,3),(5,513,512,3,6)])
def test_prototype_union(args):
    if not hasattr(host.lib, 'parallax_prototype_union'):
        pytest.skip('native arrays not built')
    fields = sample(*args)
    expected = oracle(*fields)
    actual = host.prototype_union(*fields)
    assert actual is not None
    for a,b in zip(expected, actual):
        assert a.dtype == b.dtype and a.shape == b.shape
        np.testing.assert_array_equal(a.view('u4'), b.view('u4'))


def test_prototype_union_rejects_invalid_references():
    if not hasattr(host.lib, 'parallax_prototype_union'):
        pytest.skip('native arrays not built')
    fields = sample(5, 64, 64, 8, 0)
    ids, scores, source, scale, origin, m, digs = fields
    source[-1] = len(ids)
    assert host.prototype_union(*fields) is None
    source[-1] = 0
    ids[0,0] = len(digs[0])
    assert host.prototype_union(*fields) is None
    ids[0,0] = 0
    scores[0,0] = np.nan
    assert host.prototype_union(*fields) is None
