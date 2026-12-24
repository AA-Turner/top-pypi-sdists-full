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


def test_cudaawkward_UnionArray64_U32_regular_index_1():
    toindex = cupy.array([123, 123, 123], dtype=cupy.uint32)
    current = cupy.array([123, 123, 123], dtype=cupy.uint32)
    size = 3
    fromtags = cupy.array([0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0], dtype=cupy.int64)
    length = 3
    funcC = cupy_backend['awkward_UnionArray_regular_index', cupy.uint32, cupy.uint32, cupy.int64]
    funcC(toindex, current, size, fromtags, length)

    try:
        ak_cu.synchronize_cuda()
    except:
        pytest.fail("This test case shouldn't have raised an error")
    pytest_toindex = [0, 1, 2]
    cpt.assert_allclose(toindex[:len(pytest_toindex)], cupy.array(pytest_toindex))
    pytest_current = [3, 0, 0]
    cpt.assert_allclose(current[:len(pytest_current)], cupy.array(pytest_current))

def test_cudaawkward_UnionArray64_U32_regular_index_2():
    toindex = cupy.array([123, 123, 123], dtype=cupy.uint32)
    current = cupy.array([123, 123, 123], dtype=cupy.uint32)
    size = 3
    fromtags = cupy.array([1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1], dtype=cupy.int64)
    length = 3
    funcC = cupy_backend['awkward_UnionArray_regular_index', cupy.uint32, cupy.uint32, cupy.int64]
    funcC(toindex, current, size, fromtags, length)

    try:
        ak_cu.synchronize_cuda()
    except:
        pytest.fail("This test case shouldn't have raised an error")
    pytest_toindex = [0, 1, 2]
    cpt.assert_allclose(toindex[:len(pytest_toindex)], cupy.array(pytest_toindex))
    pytest_current = [0, 3, 0]
    cpt.assert_allclose(current[:len(pytest_current)], cupy.array(pytest_current))

def test_cudaawkward_UnionArray64_U32_regular_index_3():
    toindex = cupy.array([123, 123, 123], dtype=cupy.uint32)
    current = cupy.array([123, 123, 123], dtype=cupy.uint32)
    size = 3
    fromtags = cupy.array([1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1], dtype=cupy.int64)
    length = 3
    funcC = cupy_backend['awkward_UnionArray_regular_index', cupy.uint32, cupy.uint32, cupy.int64]
    funcC(toindex, current, size, fromtags, length)

    try:
        ak_cu.synchronize_cuda()
    except:
        pytest.fail("This test case shouldn't have raised an error")
    pytest_toindex = [0, 1, 2]
    cpt.assert_allclose(toindex[:len(pytest_toindex)], cupy.array(pytest_toindex))
    pytest_current = [0, 3, 0]
    cpt.assert_allclose(current[:len(pytest_current)], cupy.array(pytest_current))

def test_cudaawkward_UnionArray64_U32_regular_index_4():
    toindex = cupy.array([123, 123, 123], dtype=cupy.uint32)
    current = cupy.array([123, 123, 123], dtype=cupy.uint32)
    size = 3
    fromtags = cupy.array([0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0], dtype=cupy.int64)
    length = 3
    funcC = cupy_backend['awkward_UnionArray_regular_index', cupy.uint32, cupy.uint32, cupy.int64]
    funcC(toindex, current, size, fromtags, length)

    try:
        ak_cu.synchronize_cuda()
    except:
        pytest.fail("This test case shouldn't have raised an error")
    pytest_toindex = [0, 1, 2]
    cpt.assert_allclose(toindex[:len(pytest_toindex)], cupy.array(pytest_toindex))
    pytest_current = [3, 0, 0]
    cpt.assert_allclose(current[:len(pytest_current)], cupy.array(pytest_current))

def test_cudaawkward_UnionArray64_U32_regular_index_5():
    toindex = cupy.array([123, 123, 123], dtype=cupy.uint32)
    current = cupy.array([123, 123, 123], dtype=cupy.uint32)
    size = 3
    fromtags = cupy.array([0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0], dtype=cupy.int64)
    length = 3
    funcC = cupy_backend['awkward_UnionArray_regular_index', cupy.uint32, cupy.uint32, cupy.int64]
    funcC(toindex, current, size, fromtags, length)

    try:
        ak_cu.synchronize_cuda()
    except:
        pytest.fail("This test case shouldn't have raised an error")
    pytest_toindex = [0, 1, 2]
    cpt.assert_allclose(toindex[:len(pytest_toindex)], cupy.array(pytest_toindex))
    pytest_current = [3, 0, 0]
    cpt.assert_allclose(current[:len(pytest_current)], cupy.array(pytest_current))

