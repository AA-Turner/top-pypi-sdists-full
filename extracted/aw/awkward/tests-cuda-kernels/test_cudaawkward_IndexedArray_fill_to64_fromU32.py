# AUTO GENERATED ON 2026-12-23 AT 23:00:27
# DO NOT EDIT BY HAND!
#
# To regenerate file, run
#
#     python dev/generate-tests.py
#

# fmt: off

import cupy
import cupy.testing as cpt
import numpy as np
import pytest

import awkward as ak
import awkward._connect.cuda as ak_cu
from awkward._backends.cupy import CupyBackend

cupy_backend = CupyBackend.instance()

def _checked_kernel(kernel):
    def checked(*args):
        error = kernel(*args)
        if error is not None and error.str is not None:
            if (error.filename or b"").startswith(b"(cuda.compute:"):
                raise ValueError(cupy_backend.format_kernel_error(error))
            message = error.str.decode(errors="surrogateescape")
            raise ValueError(f"{message} in compiled CUDA code ({kernel.key[0]})")
        return error
    return checked


def _cuda_error_pattern(message, name):
    if name in ('awkward_ListArray_getitem_jagged_apply', 'awkward_ListArray_getitem_jagged_expand', 'awkward_ListArray_getitem_next_array', 'awkward_ListArray_getitem_next_array_advanced', 'awkward_ListArray_getitem_next_at', 'awkward_ListArray_validity'):
        return ("^" + re.escape(message)
                + r"(?: while attempting to get index -?[0-9]+)?"
                + re.escape(f" (in compiled code: cuda.compute: {name})") + "$")
    return "^" + re.escape(f"{message} in compiled CUDA code ({name})") + "$"


def test_cudaawkward_IndexedArray_fill_to64_fromU32_1():
    toindex = cupy.array([123, 123, 123, 123, 123, 123], dtype=cupy.int64)
    toindexoffset = 3
    fromindex = cupy.array([1, 0, 0, 1, 1, 1, 0, 0, 1, 0, 1, 0, 1, 1], dtype=cupy.uint32)
    length = 3
    base = 3
    funcC = cupy_backend['awkward_IndexedArray_fill', cupy.int64, cupy.uint32]
    funcC(toindex, toindexoffset, fromindex, length, base)

    try:
        ak_cu.synchronize_cuda()
    except:
        pytest.fail("This test case shouldn't have raised an error")
    pytest_toindex = [123, 123, 123, 4, 3, 3]
    cpt.assert_allclose(toindex[:len(pytest_toindex)], cupy.array(pytest_toindex))

def test_cudaawkward_IndexedArray_fill_to64_fromU32_2():
    toindex = cupy.array([123, 123, 123, 123, 123, 123], dtype=cupy.int64)
    toindexoffset = 3
    fromindex = cupy.array([1, 2, 2, 3, 0, 2, 0, 2, 1, 1], dtype=cupy.uint32)
    length = 3
    base = 3
    funcC = cupy_backend['awkward_IndexedArray_fill', cupy.int64, cupy.uint32]
    funcC(toindex, toindexoffset, fromindex, length, base)

    try:
        ak_cu.synchronize_cuda()
    except:
        pytest.fail("This test case shouldn't have raised an error")
    pytest_toindex = [123, 123, 123, 4, 5, 5]
    cpt.assert_allclose(toindex[:len(pytest_toindex)], cupy.array(pytest_toindex))

def test_cudaawkward_IndexedArray_fill_to64_fromU32_3():
    toindex = cupy.array([123, 123, 123, 123, 123, 123], dtype=cupy.int64)
    toindexoffset = 3
    fromindex = cupy.array([1, 3, 0, 3, 5, 2, 0, 2, 1, 1], dtype=cupy.uint32)
    length = 3
    base = 3
    funcC = cupy_backend['awkward_IndexedArray_fill', cupy.int64, cupy.uint32]
    funcC(toindex, toindexoffset, fromindex, length, base)

    try:
        ak_cu.synchronize_cuda()
    except:
        pytest.fail("This test case shouldn't have raised an error")
    pytest_toindex = [123, 123, 123, 4, 6, 3]
    cpt.assert_allclose(toindex[:len(pytest_toindex)], cupy.array(pytest_toindex))

def test_cudaawkward_IndexedArray_fill_to64_fromU32_4():
    toindex = cupy.array([123, 123, 123, 123, 123, 123], dtype=cupy.int64)
    toindexoffset = 3
    fromindex = cupy.array([1, 4, 2, 3, 1, 2, 3, 1, 4, 3, 2, 1, 3, 2, 4, 5, 1, 2, 3, 4, 5], dtype=cupy.uint32)
    length = 3
    base = 3
    funcC = cupy_backend['awkward_IndexedArray_fill', cupy.int64, cupy.uint32]
    funcC(toindex, toindexoffset, fromindex, length, base)

    try:
        ak_cu.synchronize_cuda()
    except:
        pytest.fail("This test case shouldn't have raised an error")
    pytest_toindex = [123, 123, 123, 4, 7, 5]
    cpt.assert_allclose(toindex[:len(pytest_toindex)], cupy.array(pytest_toindex))

def test_cudaawkward_IndexedArray_fill_to64_fromU32_5():
    toindex = cupy.array([123, 123, 123, 123, 123, 123], dtype=cupy.int64)
    toindexoffset = 3
    fromindex = cupy.array([0, 0, 0, 0, 0, 0, 0, 0, 0, 0], dtype=cupy.uint32)
    length = 3
    base = 3
    funcC = cupy_backend['awkward_IndexedArray_fill', cupy.int64, cupy.uint32]
    funcC(toindex, toindexoffset, fromindex, length, base)

    try:
        ak_cu.synchronize_cuda()
    except:
        pytest.fail("This test case shouldn't have raised an error")
    pytest_toindex = [123, 123, 123, 3, 3, 3]
    cpt.assert_allclose(toindex[:len(pytest_toindex)], cupy.array(pytest_toindex))

