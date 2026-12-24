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


def test_cudaawkward_RegularArray_getitem_next_array_regularize_64_1():
    toarray = cupy.array([123, 123, 123], dtype=cupy.int64)
    fromarray = cupy.array([1, 1, 1, 1, 1, 1, 1, 1, 1, 1], dtype=cupy.int64)
    lenarray = 3
    size = 3
    funcC = cupy_backend['awkward_RegularArray_getitem_next_array_regularize', cupy.int64, cupy.int64]
    funcC = _checked_kernel(funcC)
    funcC(toarray, fromarray, lenarray, size)

    try:
        ak_cu.synchronize_cuda()
    except:
        pytest.fail("This test case shouldn't have raised an error")
    pytest_toarray = [1, 1, 1]
    cpt.assert_allclose(toarray[:len(pytest_toarray)], cupy.array(pytest_toarray))

def test_cudaawkward_RegularArray_getitem_next_array_regularize_64_2():
    toarray = cupy.array([123, 123, 123], dtype=cupy.int64)
    fromarray = cupy.array([1, 1, 1, 1, 1, 1, 1, 1, 1, 1], dtype=cupy.int64)
    lenarray = 3
    size = 2
    funcC = cupy_backend['awkward_RegularArray_getitem_next_array_regularize', cupy.int64, cupy.int64]
    funcC = _checked_kernel(funcC)
    funcC(toarray, fromarray, lenarray, size)

    try:
        ak_cu.synchronize_cuda()
    except:
        pytest.fail("This test case shouldn't have raised an error")
    pytest_toarray = [1, 1, 1]
    cpt.assert_allclose(toarray[:len(pytest_toarray)], cupy.array(pytest_toarray))

def test_cudaawkward_RegularArray_getitem_next_array_regularize_64_3():
    toarray = cupy.array([123], dtype=cupy.int64)
    fromarray = cupy.array([1, 1, 1, 1, 1, 1, 1, 1, 1, 1], dtype=cupy.int64)
    lenarray = 3
    size = 1
    funcC = cupy_backend['awkward_RegularArray_getitem_next_array_regularize', cupy.int64, cupy.int64]
    funcC = _checked_kernel(funcC)

def test_cudaawkward_RegularArray_getitem_next_array_regularize_64_4():
    toarray = cupy.array([123, 123, 123], dtype=cupy.int64)
    fromarray = cupy.array([1, 1, 1, 1, 1, 1, 1, 1, 1, 1], dtype=cupy.int64)
    lenarray = 3
    size = 2
    funcC = cupy_backend['awkward_RegularArray_getitem_next_array_regularize', cupy.int64, cupy.int64]
    funcC = _checked_kernel(funcC)
    funcC(toarray, fromarray, lenarray, size)

    try:
        ak_cu.synchronize_cuda()
    except:
        pytest.fail("This test case shouldn't have raised an error")
    pytest_toarray = [1, 1, 1]
    cpt.assert_allclose(toarray[:len(pytest_toarray)], cupy.array(pytest_toarray))

def test_cudaawkward_RegularArray_getitem_next_array_regularize_64_5():
    toarray = cupy.array([123], dtype=cupy.int64)
    fromarray = cupy.array([1, 1, 1, 1, 1, 1, 1, 1, 1, 1], dtype=cupy.int64)
    lenarray = 3
    size = 0
    funcC = cupy_backend['awkward_RegularArray_getitem_next_array_regularize', cupy.int64, cupy.int64]
    funcC = _checked_kernel(funcC)

def test_cudaawkward_RegularArray_getitem_next_array_regularize_64_6():
    toarray = cupy.array([123, 123], dtype=cupy.int64)
    fromarray = cupy.array([2, 3, 3, 4, 5, 5, 5, 5, 5, 6, 7, 8, 10, 11], dtype=cupy.int64)
    lenarray = 3
    size = 3
    funcC = cupy_backend['awkward_RegularArray_getitem_next_array_regularize', cupy.int64, cupy.int64]
    funcC = _checked_kernel(funcC)

def test_cudaawkward_RegularArray_getitem_next_array_regularize_64_7():
    toarray = cupy.array([123], dtype=cupy.int64)
    fromarray = cupy.array([2, 3, 3, 4, 5, 5, 5, 5, 5, 6, 7, 8, 10, 11], dtype=cupy.int64)
    lenarray = 3
    size = 2
    funcC = cupy_backend['awkward_RegularArray_getitem_next_array_regularize', cupy.int64, cupy.int64]
    funcC = _checked_kernel(funcC)

def test_cudaawkward_RegularArray_getitem_next_array_regularize_64_8():
    toarray = cupy.array([123], dtype=cupy.int64)
    fromarray = cupy.array([2, 3, 3, 4, 5, 5, 5, 5, 5, 6, 7, 8, 10, 11], dtype=cupy.int64)
    lenarray = 3
    size = 1
    funcC = cupy_backend['awkward_RegularArray_getitem_next_array_regularize', cupy.int64, cupy.int64]
    funcC = _checked_kernel(funcC)

def test_cudaawkward_RegularArray_getitem_next_array_regularize_64_9():
    toarray = cupy.array([123], dtype=cupy.int64)
    fromarray = cupy.array([2, 3, 3, 4, 5, 5, 5, 5, 5, 6, 7, 8, 10, 11], dtype=cupy.int64)
    lenarray = 3
    size = 2
    funcC = cupy_backend['awkward_RegularArray_getitem_next_array_regularize', cupy.int64, cupy.int64]
    funcC = _checked_kernel(funcC)

def test_cudaawkward_RegularArray_getitem_next_array_regularize_64_10():
    toarray = cupy.array([123], dtype=cupy.int64)
    fromarray = cupy.array([2, 3, 3, 4, 5, 5, 5, 5, 5, 6, 7, 8, 10, 11], dtype=cupy.int64)
    lenarray = 3
    size = 0
    funcC = cupy_backend['awkward_RegularArray_getitem_next_array_regularize', cupy.int64, cupy.int64]
    funcC = _checked_kernel(funcC)

def test_cudaawkward_RegularArray_getitem_next_array_regularize_64_11():
    toarray = cupy.array([123, 123, 123], dtype=cupy.int64)
    fromarray = cupy.array([2, 1, 0, 1, 2, 0, 1, 2, 2, 2, 1, 2, 1, 0, 0, 0, 0], dtype=cupy.int64)
    lenarray = 3
    size = 3
    funcC = cupy_backend['awkward_RegularArray_getitem_next_array_regularize', cupy.int64, cupy.int64]
    funcC = _checked_kernel(funcC)
    funcC(toarray, fromarray, lenarray, size)

    try:
        ak_cu.synchronize_cuda()
    except:
        pytest.fail("This test case shouldn't have raised an error")
    pytest_toarray = [2, 1, 0]
    cpt.assert_allclose(toarray[:len(pytest_toarray)], cupy.array(pytest_toarray))

def test_cudaawkward_RegularArray_getitem_next_array_regularize_64_12():
    toarray = cupy.array([123], dtype=cupy.int64)
    fromarray = cupy.array([2, 1, 0, 1, 2, 0, 1, 2, 2, 2, 1, 2, 1, 0, 0, 0, 0], dtype=cupy.int64)
    lenarray = 3
    size = 2
    funcC = cupy_backend['awkward_RegularArray_getitem_next_array_regularize', cupy.int64, cupy.int64]
    funcC = _checked_kernel(funcC)

def test_cudaawkward_RegularArray_getitem_next_array_regularize_64_13():
    toarray = cupy.array([123], dtype=cupy.int64)
    fromarray = cupy.array([2, 1, 0, 1, 2, 0, 1, 2, 2, 2, 1, 2, 1, 0, 0, 0, 0], dtype=cupy.int64)
    lenarray = 3
    size = 1
    funcC = cupy_backend['awkward_RegularArray_getitem_next_array_regularize', cupy.int64, cupy.int64]
    funcC = _checked_kernel(funcC)

def test_cudaawkward_RegularArray_getitem_next_array_regularize_64_14():
    toarray = cupy.array([123], dtype=cupy.int64)
    fromarray = cupy.array([2, 1, 0, 1, 2, 0, 1, 2, 2, 2, 1, 2, 1, 0, 0, 0, 0], dtype=cupy.int64)
    lenarray = 3
    size = 2
    funcC = cupy_backend['awkward_RegularArray_getitem_next_array_regularize', cupy.int64, cupy.int64]
    funcC = _checked_kernel(funcC)

def test_cudaawkward_RegularArray_getitem_next_array_regularize_64_15():
    toarray = cupy.array([123], dtype=cupy.int64)
    fromarray = cupy.array([2, 1, 0, 1, 2, 0, 1, 2, 2, 2, 1, 2, 1, 0, 0, 0, 0], dtype=cupy.int64)
    lenarray = 3
    size = 0
    funcC = cupy_backend['awkward_RegularArray_getitem_next_array_regularize', cupy.int64, cupy.int64]
    funcC = _checked_kernel(funcC)

def test_cudaawkward_RegularArray_getitem_next_array_regularize_64_16():
    toarray = cupy.array([123, 123, 123], dtype=cupy.int64)
    fromarray = cupy.array([1, 0, 2, 3, 1, 2, 0, 0, 1, 1, 2, 3, 1, 2, 3, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1], dtype=cupy.int64)
    lenarray = 3
    size = 3
    funcC = cupy_backend['awkward_RegularArray_getitem_next_array_regularize', cupy.int64, cupy.int64]
    funcC = _checked_kernel(funcC)
    funcC(toarray, fromarray, lenarray, size)

    try:
        ak_cu.synchronize_cuda()
    except:
        pytest.fail("This test case shouldn't have raised an error")
    pytest_toarray = [1, 0, 2]
    cpt.assert_allclose(toarray[:len(pytest_toarray)], cupy.array(pytest_toarray))

def test_cudaawkward_RegularArray_getitem_next_array_regularize_64_17():
    toarray = cupy.array([123, 123, 123], dtype=cupy.int64)
    fromarray = cupy.array([1, 0, 2, 3, 1, 2, 0, 0, 1, 1, 2, 3, 1, 2, 3, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1], dtype=cupy.int64)
    lenarray = 3
    size = 2
    funcC = cupy_backend['awkward_RegularArray_getitem_next_array_regularize', cupy.int64, cupy.int64]
    funcC = _checked_kernel(funcC)

def test_cudaawkward_RegularArray_getitem_next_array_regularize_64_18():
    toarray = cupy.array([123], dtype=cupy.int64)
    fromarray = cupy.array([1, 0, 2, 3, 1, 2, 0, 0, 1, 1, 2, 3, 1, 2, 3, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1], dtype=cupy.int64)
    lenarray = 3
    size = 1
    funcC = cupy_backend['awkward_RegularArray_getitem_next_array_regularize', cupy.int64, cupy.int64]
    funcC = _checked_kernel(funcC)

def test_cudaawkward_RegularArray_getitem_next_array_regularize_64_19():
    toarray = cupy.array([123, 123, 123], dtype=cupy.int64)
    fromarray = cupy.array([1, 0, 2, 3, 1, 2, 0, 0, 1, 1, 2, 3, 1, 2, 3, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1], dtype=cupy.int64)
    lenarray = 3
    size = 2
    funcC = cupy_backend['awkward_RegularArray_getitem_next_array_regularize', cupy.int64, cupy.int64]
    funcC = _checked_kernel(funcC)

def test_cudaawkward_RegularArray_getitem_next_array_regularize_64_20():
    toarray = cupy.array([123], dtype=cupy.int64)
    fromarray = cupy.array([1, 0, 2, 3, 1, 2, 0, 0, 1, 1, 2, 3, 1, 2, 3, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1], dtype=cupy.int64)
    lenarray = 3
    size = 0
    funcC = cupy_backend['awkward_RegularArray_getitem_next_array_regularize', cupy.int64, cupy.int64]
    funcC = _checked_kernel(funcC)

def test_cudaawkward_RegularArray_getitem_next_array_regularize_64_21():
    toarray = cupy.array([123, 123, 123], dtype=cupy.int64)
    fromarray = cupy.array([0, 0, 0, 0, 0, 0, 0, 0], dtype=cupy.int64)
    lenarray = 3
    size = 3
    funcC = cupy_backend['awkward_RegularArray_getitem_next_array_regularize', cupy.int64, cupy.int64]
    funcC = _checked_kernel(funcC)
    funcC(toarray, fromarray, lenarray, size)

    try:
        ak_cu.synchronize_cuda()
    except:
        pytest.fail("This test case shouldn't have raised an error")
    pytest_toarray = [0, 0, 0]
    cpt.assert_allclose(toarray[:len(pytest_toarray)], cupy.array(pytest_toarray))

def test_cudaawkward_RegularArray_getitem_next_array_regularize_64_22():
    toarray = cupy.array([123, 123, 123], dtype=cupy.int64)
    fromarray = cupy.array([0, 0, 0, 0, 0, 0, 0, 0], dtype=cupy.int64)
    lenarray = 3
    size = 2
    funcC = cupy_backend['awkward_RegularArray_getitem_next_array_regularize', cupy.int64, cupy.int64]
    funcC = _checked_kernel(funcC)
    funcC(toarray, fromarray, lenarray, size)

    try:
        ak_cu.synchronize_cuda()
    except:
        pytest.fail("This test case shouldn't have raised an error")
    pytest_toarray = [0, 0, 0]
    cpt.assert_allclose(toarray[:len(pytest_toarray)], cupy.array(pytest_toarray))

def test_cudaawkward_RegularArray_getitem_next_array_regularize_64_23():
    toarray = cupy.array([123, 123, 123], dtype=cupy.int64)
    fromarray = cupy.array([0, 0, 0, 0, 0, 0, 0, 0], dtype=cupy.int64)
    lenarray = 3
    size = 1
    funcC = cupy_backend['awkward_RegularArray_getitem_next_array_regularize', cupy.int64, cupy.int64]
    funcC = _checked_kernel(funcC)
    funcC(toarray, fromarray, lenarray, size)

    try:
        ak_cu.synchronize_cuda()
    except:
        pytest.fail("This test case shouldn't have raised an error")
    pytest_toarray = [0, 0, 0]
    cpt.assert_allclose(toarray[:len(pytest_toarray)], cupy.array(pytest_toarray))

def test_cudaawkward_RegularArray_getitem_next_array_regularize_64_24():
    toarray = cupy.array([123, 123, 123], dtype=cupy.int64)
    fromarray = cupy.array([0, 0, 0, 0, 0, 0, 0, 0], dtype=cupy.int64)
    lenarray = 3
    size = 2
    funcC = cupy_backend['awkward_RegularArray_getitem_next_array_regularize', cupy.int64, cupy.int64]
    funcC = _checked_kernel(funcC)
    funcC(toarray, fromarray, lenarray, size)

    try:
        ak_cu.synchronize_cuda()
    except:
        pytest.fail("This test case shouldn't have raised an error")
    pytest_toarray = [0, 0, 0]
    cpt.assert_allclose(toarray[:len(pytest_toarray)], cupy.array(pytest_toarray))

def test_cudaawkward_RegularArray_getitem_next_array_regularize_64_25():
    toarray = cupy.array([123], dtype=cupy.int64)
    fromarray = cupy.array([0, 0, 0, 0, 0, 0, 0, 0], dtype=cupy.int64)
    lenarray = 3
    size = 0
    funcC = cupy_backend['awkward_RegularArray_getitem_next_array_regularize', cupy.int64, cupy.int64]
    funcC = _checked_kernel(funcC)

