import numpy as np
from parallax import _spherical as geo


def test_cancelled_frame_retains_length_but_not_direction():
    q = np.array([[1., 0.]], np.float32)
    row = np.zeros(1, np.int64)
    plan = row, row.copy(), row.copy(), np.ones(1)
    seed = {(0, 0): (-q[0], 1., 51.)}
    valid, length, conf = np.array([True]), np.array([7.]), np.array([1.])
    out, size, phi = geo.white_frames(plan, seed, q, valid, length, conf, .25, 1.)
    np.testing.assert_array_equal(size, length)
    np.testing.assert_array_equal(phi, [.25])
    np.testing.assert_array_equal(out, np.zeros_like(q))

    # A protein uses its unmodified final depth and no middle depth
    # on the same exact cancellation.
    out, *_ = geo.whitened(row, plan[-1], row, np.ones(1), np.array([51.]),
                           [-q, -q], [q, q], valid, conf, length, .25, 1.)
    np.testing.assert_array_equal(out[0], q)
    np.testing.assert_array_equal(out[1], np.zeros_like(q))
