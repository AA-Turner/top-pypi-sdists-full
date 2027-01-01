"""Pure-FASM SSE2 numpy demo (compiled via pyfasmc + sdk/include/numpy_fast.inc)."""

from __future__ import annotations

import numpy as np


def main() -> None:
    a: np.NdArray = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    b: np.NdArray = np.ones(5)
    c: np.NdArray = np.add(a, b)
    print("c:", c)
    print("sum:", np.sum(a), "mean:", np.mean(a), "dot:", np.dot(a, c))
    print("min:", np.min(a), "max:", np.max(a), "norm:", np.norm(np.array([3.0, 4.0])))

    m: np.NdArray = np.zeros2d(2, 3)
    m.set2(0, 0, 1.0)
    m.set2(0, 1, 2.0)
    m.set2(0, 2, 3.0)
    m.set2(1, 0, 4.0)
    m.set2(1, 1, 5.0)
    m.set2(1, 2, 6.0)
    mt: np.NdArray = np.transpose(m)
    prod: np.NdArray = np.matmul(m, mt)
    print("mm:", prod.get2(0, 0), prod.get2(0, 1), prod.get2(1, 0), prod.get2(1, 1))


if __name__ == "__main__":
    main()
