# AUTO GENERATED ON 2026-12-23 AT 23:00:27
# DO NOT EDIT BY HAND!
#
# To regenerate file, run
#
#     python dev/generate-tests.py
#

# fmt: off

import ctypes
import numpy as np
import pytest

from awkward_cpp.cpu_kernels import lib

def test_unit_cpuawkward_argsort_float64_uint32_1():
    toptr = [123, 123, 123, 123, 123, 123, 123]
    toptr = (ctypes.c_int64*len(toptr))(*toptr)
    toptr = [-1, -1, -1, -1, -1, -1, -1]
    toptr = (ctypes.c_int64*len(toptr))(*toptr)
    fromptr = [0, 0, 1, 0, 1, 0, 0]
    fromptr = (ctypes.c_double*len(fromptr))(*fromptr)
    offsets = [2, 4, 4, 6]
    offsets = (ctypes.c_uint32*len(offsets))(*offsets)
    offsetslength = 4
    length = 7
    ascending = True
    stable = True
    funcC = getattr(lib, 'awkward_argsort_float64_uint32')
    ret_pass = funcC(toptr, fromptr, length, offsets, offsetslength, ascending, stable)
    pytest_toptr = [0, 1, 1, 0, 1, 0, 6]
    assert toptr[:len(pytest_toptr)] == pytest.approx(pytest_toptr)
    assert not ret_pass.str

def test_unit_cpuawkward_argsort_float64_uint32_2():
    toptr = [123, 123, 123, 123, 123, 123, 123]
    toptr = (ctypes.c_int64*len(toptr))(*toptr)
    toptr = [-1, -1, -1, -1, -1, -1, -1]
    toptr = (ctypes.c_int64*len(toptr))(*toptr)
    fromptr = [0, 0, 1, 0, 1, 0, 0]
    fromptr = (ctypes.c_double*len(fromptr))(*fromptr)
    offsets = [2, 4, 4, 6]
    offsets = (ctypes.c_uint32*len(offsets))(*offsets)
    offsetslength = 4
    length = 7
    ascending = False
    stable = True
    funcC = getattr(lib, 'awkward_argsort_float64_uint32')
    ret_pass = funcC(toptr, fromptr, length, offsets, offsetslength, ascending, stable)
    pytest_toptr = [0, 1, 0, 1, 0, 1, 6]
    assert toptr[:len(pytest_toptr)] == pytest.approx(pytest_toptr)
    assert not ret_pass.str

def test_unit_cpuawkward_argsort_float64_uint32_3():
    toptr = [123, 123, 123, 123, 123, 123, 123]
    toptr = (ctypes.c_int64*len(toptr))(*toptr)
    toptr = [-1, -1, -1, -1, -1, -1, -1]
    toptr = (ctypes.c_int64*len(toptr))(*toptr)
    fromptr = [0, 0, 1, 0, 1, 0, 0]
    fromptr = (ctypes.c_double*len(fromptr))(*fromptr)
    offsets = [2, 1]
    offsets = (ctypes.c_uint32*len(offsets))(*offsets)
    offsetslength = 2
    length = 7
    ascending = True
    stable = True
    funcC = getattr(lib, 'awkward_argsort_float64_uint32')
    assert funcC(toptr, fromptr, length, offsets, offsetslength, ascending, stable).str.decode('utf-8') == "offsets must be nondecreasing"

def test_unit_cpuawkward_argsort_float64_uint32_4():
    toptr = [123, 123, 123, 123, 123]
    toptr = (ctypes.c_int64*len(toptr))(*toptr)
    toptr = [1, 1, 1, 1, 1]
    toptr = (ctypes.c_int64*len(toptr))(*toptr)
    fromptr = [1, 0, 0, 1, 1]
    fromptr = (ctypes.c_double*len(fromptr))(*fromptr)
    offsets = [0, 2]
    offsets = (ctypes.c_uint32*len(offsets))(*offsets)
    offsetslength = 2
    length = -1
    ascending = True
    stable = True
    funcC = getattr(lib, 'awkward_argsort_float64_uint32')
    assert funcC(toptr, fromptr, length, offsets, offsetslength, ascending, stable).str.decode('utf-8') == "length must be non-negative"

def test_unit_cpuawkward_argsort_float64_uint32_5():
    toptr = [123, 123, 123, 123, 123]
    toptr = (ctypes.c_int64*len(toptr))(*toptr)
    toptr = [1, 1, 1, 1, 1]
    toptr = (ctypes.c_int64*len(toptr))(*toptr)
    fromptr = [1, 0, 0, 1, 1]
    fromptr = (ctypes.c_double*len(fromptr))(*fromptr)
    offsets = [0]
    offsets = (ctypes.c_uint32*len(offsets))(*offsets)
    offsetslength = -1
    length = 5
    ascending = True
    stable = True
    funcC = getattr(lib, 'awkward_argsort_float64_uint32')
    assert funcC(toptr, fromptr, length, offsets, offsetslength, ascending, stable).str.decode('utf-8') == "offsetslength must be non-negative"

def test_unit_cpuawkward_argsort_float64_uint32_6():
    toptr = [123, 123, 123, 123, 123]
    toptr = (ctypes.c_int64*len(toptr))(*toptr)
    toptr = [1, 1, 1, 1, 1]
    toptr = (ctypes.c_int64*len(toptr))(*toptr)
    fromptr = [1, 0, 0, 1, 1]
    fromptr = (ctypes.c_double*len(fromptr))(*fromptr)
    offsets = [1, 2]
    offsets = (ctypes.c_uint32*len(offsets))(*offsets)
    offsetslength = 2
    length = 5
    ascending = True
    stable = True
    funcC = getattr(lib, 'awkward_argsort_float64_uint32')
    ret_pass = funcC(toptr, fromptr, length, offsets, offsetslength, ascending, stable)
    pytest_toptr = [0, 0, 2, 3, 4]
    assert toptr[:len(pytest_toptr)] == pytest.approx(pytest_toptr)
    assert not ret_pass.str

def test_unit_cpuawkward_argsort_float64_uint32_7():
    toptr = [123, 123, 123, 123, 123]
    toptr = (ctypes.c_int64*len(toptr))(*toptr)
    toptr = [1, 1, 1, 1, 1]
    toptr = (ctypes.c_int64*len(toptr))(*toptr)
    fromptr = [1, 0, 0, 1, 1]
    fromptr = (ctypes.c_double*len(fromptr))(*fromptr)
    offsets = [0, 3, 2]
    offsets = (ctypes.c_uint32*len(offsets))(*offsets)
    offsetslength = 3
    length = 5
    ascending = True
    stable = True
    funcC = getattr(lib, 'awkward_argsort_float64_uint32')
    assert funcC(toptr, fromptr, length, offsets, offsetslength, ascending, stable).str.decode('utf-8') == "offsets must be nondecreasing"

def test_unit_cpuawkward_argsort_float64_uint32_8():
    toptr = [123, 123, 123, 123, 123]
    toptr = (ctypes.c_int64*len(toptr))(*toptr)
    toptr = [1, 1, 1, 1, 1]
    toptr = (ctypes.c_int64*len(toptr))(*toptr)
    fromptr = [1, 0, 0, 1, 1]
    fromptr = (ctypes.c_double*len(fromptr))(*fromptr)
    offsets = [0, 6]
    offsets = (ctypes.c_uint32*len(offsets))(*offsets)
    offsetslength = 2
    length = 5
    ascending = True
    stable = True
    funcC = getattr(lib, 'awkward_argsort_float64_uint32')
    assert funcC(toptr, fromptr, length, offsets, offsetslength, ascending, stable).str.decode('utf-8') == "offsets exceed length"

def test_unit_cpuawkward_argsort_float64_uint32_9():
    toptr = [123, 123, 123, 123, 123]
    toptr = (ctypes.c_int64*len(toptr))(*toptr)
    toptr = [-1, -1, -1, -1, -1]
    toptr = (ctypes.c_int64*len(toptr))(*toptr)
    fromptr = [1, 0, 0, 1, 1]
    fromptr = (ctypes.c_double*len(fromptr))(*fromptr)
    offsets = [0, 2]
    offsets = (ctypes.c_uint32*len(offsets))(*offsets)
    offsetslength = 2
    length = 5
    ascending = True
    stable = True
    funcC = getattr(lib, 'awkward_argsort_float64_uint32')
    ret_pass = funcC(toptr, fromptr, length, offsets, offsetslength, ascending, stable)
    pytest_toptr = [1, 0, 2, 3, 4]
    assert toptr[:len(pytest_toptr)] == pytest.approx(pytest_toptr)
    assert not ret_pass.str

def test_unit_cpuawkward_argsort_float64_uint32_10():
    toptr = [123, 123, 123, 123, 123]
    toptr = (ctypes.c_int64*len(toptr))(*toptr)
    toptr = [-1, -1, -1, -1, -1]
    toptr = (ctypes.c_int64*len(toptr))(*toptr)
    fromptr = [1, 0, 0, 1, 1]
    fromptr = (ctypes.c_double*len(fromptr))(*fromptr)
    offsets = [0, 0, 0]
    offsets = (ctypes.c_uint32*len(offsets))(*offsets)
    offsetslength = 3
    length = 5
    ascending = True
    stable = True
    funcC = getattr(lib, 'awkward_argsort_float64_uint32')
    ret_pass = funcC(toptr, fromptr, length, offsets, offsetslength, ascending, stable)
    pytest_toptr = [0, 1, 2, 3, 4]
    assert toptr[:len(pytest_toptr)] == pytest.approx(pytest_toptr)
    assert not ret_pass.str

def test_unit_cpuawkward_argsort_float64_uint32_11():
    toptr = [123, 123, 123, 123, 123]
    toptr = (ctypes.c_int64*len(toptr))(*toptr)
    toptr = [-1, -1, -1, -1, -1]
    toptr = (ctypes.c_int64*len(toptr))(*toptr)
    fromptr = [1, 0, 0, 1, 1]
    fromptr = (ctypes.c_double*len(fromptr))(*fromptr)
    offsets = [0, 2, 5]
    offsets = (ctypes.c_uint32*len(offsets))(*offsets)
    offsetslength = 2
    length = 5
    ascending = True
    stable = True
    funcC = getattr(lib, 'awkward_argsort_float64_uint32')
    ret_pass = funcC(toptr, fromptr, length, offsets, offsetslength, ascending, stable)
    pytest_toptr = [1, 0, 2, 3, 4]
    assert toptr[:len(pytest_toptr)] == pytest.approx(pytest_toptr)
    assert not ret_pass.str

