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

def test_unit_cpuawkward_sort_float64_1():
    toptr = [123.0, 123.0, 123.0, 123.0, 123.0, 123.0, 123.0]
    toptr = (ctypes.c_double*len(toptr))(*toptr)
    toptr = [1, 1, 1, 1, 1, 1, 1]
    toptr = (ctypes.c_double*len(toptr))(*toptr)
    fromptr = [0, 0, 1, 0, 1, 0, 0]
    fromptr = (ctypes.c_double*len(fromptr))(*fromptr)
    offsets = [2, 4, 4, 6]
    offsets = (ctypes.c_int64*len(offsets))(*offsets)
    offsetslength = 4
    length = 7
    ascending = True
    stable = True
    funcC = getattr(lib, 'awkward_sort_float64')
    ret_pass = funcC(toptr, fromptr, length, offsets, offsetslength, ascending, stable)
    pytest_toptr = [0, 0, 0, 1, 0, 1, 1]
    assert toptr[:len(pytest_toptr)] == pytest.approx(pytest_toptr)
    assert not ret_pass.str

def test_unit_cpuawkward_sort_float64_2():
    toptr = [123.0, 123.0, 123.0, 123.0, 123.0, 123.0, 123.0]
    toptr = (ctypes.c_double*len(toptr))(*toptr)
    toptr = [1, 1, 1, 1, 1, 1, 1]
    toptr = (ctypes.c_double*len(toptr))(*toptr)
    fromptr = [0, 0, 1, 0, 1, 0, 0]
    fromptr = (ctypes.c_double*len(fromptr))(*fromptr)
    offsets = [2, 4, 4, 6]
    offsets = (ctypes.c_int64*len(offsets))(*offsets)
    offsetslength = 4
    length = 7
    ascending = False
    stable = True
    funcC = getattr(lib, 'awkward_sort_float64')
    ret_pass = funcC(toptr, fromptr, length, offsets, offsetslength, ascending, stable)
    pytest_toptr = [0, 0, 1, 0, 1, 0, 1]
    assert toptr[:len(pytest_toptr)] == pytest.approx(pytest_toptr)
    assert not ret_pass.str

def test_unit_cpuawkward_sort_float64_3():
    toptr = [123.0, 123.0, 123.0, 123.0, 123.0, 123.0, 123.0]
    toptr = (ctypes.c_double*len(toptr))(*toptr)
    toptr = [1, 1, 1, 1, 1, 1, 1]
    toptr = (ctypes.c_double*len(toptr))(*toptr)
    fromptr = [0, 0, 1, 0, 1, 0, 0]
    fromptr = (ctypes.c_double*len(fromptr))(*fromptr)
    offsets = [2, 1]
    offsets = (ctypes.c_int64*len(offsets))(*offsets)
    offsetslength = 2
    length = 7
    ascending = True
    stable = True
    funcC = getattr(lib, 'awkward_sort_float64')
    assert funcC(toptr, fromptr, length, offsets, offsetslength, ascending, stable).str.decode('utf-8') == "offsets must be nondecreasing"

def test_unit_cpuawkward_sort_float64_4():
    toptr = [123.0, 123.0, 123.0, 123.0, 123.0]
    toptr = (ctypes.c_double*len(toptr))(*toptr)
    toptr = [1, 1, 1, 1, 1]
    toptr = (ctypes.c_double*len(toptr))(*toptr)
    fromptr = [1, 0, 0, 1, 1]
    fromptr = (ctypes.c_double*len(fromptr))(*fromptr)
    offsets = [0, 2]
    offsets = (ctypes.c_int64*len(offsets))(*offsets)
    offsetslength = 2
    length = -1
    ascending = True
    stable = True
    funcC = getattr(lib, 'awkward_sort_float64')
    assert funcC(toptr, fromptr, length, offsets, offsetslength, ascending, stable).str.decode('utf-8') == "length must be non-negative"

def test_unit_cpuawkward_sort_float64_5():
    toptr = [123.0, 123.0, 123.0, 123.0, 123.0]
    toptr = (ctypes.c_double*len(toptr))(*toptr)
    toptr = [1, 1, 1, 1, 1]
    toptr = (ctypes.c_double*len(toptr))(*toptr)
    fromptr = [1, 0, 0, 1, 1]
    fromptr = (ctypes.c_double*len(fromptr))(*fromptr)
    offsets = [0]
    offsets = (ctypes.c_int64*len(offsets))(*offsets)
    offsetslength = -1
    length = 5
    ascending = True
    stable = True
    funcC = getattr(lib, 'awkward_sort_float64')
    assert funcC(toptr, fromptr, length, offsets, offsetslength, ascending, stable).str.decode('utf-8') == "offsetslength must be non-negative"

def test_unit_cpuawkward_sort_float64_6():
    toptr = [123.0, 123.0, 123.0, 123.0, 123.0]
    toptr = (ctypes.c_double*len(toptr))(*toptr)
    toptr = [1, 1, 1, 1, 1]
    toptr = (ctypes.c_double*len(toptr))(*toptr)
    fromptr = [1, 0, 0, 1, 1]
    fromptr = (ctypes.c_double*len(fromptr))(*fromptr)
    offsets = [1, 2]
    offsets = (ctypes.c_int64*len(offsets))(*offsets)
    offsetslength = 2
    length = 5
    ascending = True
    stable = True
    funcC = getattr(lib, 'awkward_sort_float64')
    ret_pass = funcC(toptr, fromptr, length, offsets, offsetslength, ascending, stable)
    pytest_toptr = [1, 0, 1, 1, 1]
    assert toptr[:len(pytest_toptr)] == pytest.approx(pytest_toptr)
    assert not ret_pass.str

def test_unit_cpuawkward_sort_float64_7():
    toptr = [123.0, 123.0, 123.0, 123.0, 123.0]
    toptr = (ctypes.c_double*len(toptr))(*toptr)
    toptr = [1, 1, 1, 1, 1]
    toptr = (ctypes.c_double*len(toptr))(*toptr)
    fromptr = [1, 0, 0, 1, 1]
    fromptr = (ctypes.c_double*len(fromptr))(*fromptr)
    offsets = [0, 3, 2]
    offsets = (ctypes.c_int64*len(offsets))(*offsets)
    offsetslength = 3
    length = 5
    ascending = True
    stable = True
    funcC = getattr(lib, 'awkward_sort_float64')
    assert funcC(toptr, fromptr, length, offsets, offsetslength, ascending, stable).str.decode('utf-8') == "offsets must be nondecreasing"

def test_unit_cpuawkward_sort_float64_8():
    toptr = [123.0, 123.0, 123.0, 123.0, 123.0]
    toptr = (ctypes.c_double*len(toptr))(*toptr)
    toptr = [1, 1, 1, 1, 1]
    toptr = (ctypes.c_double*len(toptr))(*toptr)
    fromptr = [1, 0, 0, 1, 1]
    fromptr = (ctypes.c_double*len(fromptr))(*fromptr)
    offsets = [0, 6]
    offsets = (ctypes.c_int64*len(offsets))(*offsets)
    offsetslength = 2
    length = 5
    ascending = True
    stable = True
    funcC = getattr(lib, 'awkward_sort_float64')
    assert funcC(toptr, fromptr, length, offsets, offsetslength, ascending, stable).str.decode('utf-8') == "offsets exceed length"

def test_unit_cpuawkward_sort_float64_9():
    toptr = [123.0, 123.0, 123.0, 123.0, 123.0]
    toptr = (ctypes.c_double*len(toptr))(*toptr)
    toptr = [1, 1, 1, 1, 1]
    toptr = (ctypes.c_double*len(toptr))(*toptr)
    fromptr = [1, 0, 0, 1, 1]
    fromptr = (ctypes.c_double*len(fromptr))(*fromptr)
    offsets = [0, 2]
    offsets = (ctypes.c_int64*len(offsets))(*offsets)
    offsetslength = 2
    length = 5
    ascending = True
    stable = True
    funcC = getattr(lib, 'awkward_sort_float64')
    ret_pass = funcC(toptr, fromptr, length, offsets, offsetslength, ascending, stable)
    pytest_toptr = [0, 1, 1, 1, 1]
    assert toptr[:len(pytest_toptr)] == pytest.approx(pytest_toptr)
    assert not ret_pass.str

def test_unit_cpuawkward_sort_float64_10():
    toptr = [123.0, 123.0, 123.0, 123.0, 123.0]
    toptr = (ctypes.c_double*len(toptr))(*toptr)
    toptr = [1, 1, 1, 1, 1]
    toptr = (ctypes.c_double*len(toptr))(*toptr)
    fromptr = [1, 0, 0, 1, 1]
    fromptr = (ctypes.c_double*len(fromptr))(*fromptr)
    offsets = [0, 0, 0]
    offsets = (ctypes.c_int64*len(offsets))(*offsets)
    offsetslength = 3
    length = 5
    ascending = True
    stable = True
    funcC = getattr(lib, 'awkward_sort_float64')
    ret_pass = funcC(toptr, fromptr, length, offsets, offsetslength, ascending, stable)
    pytest_toptr = [1, 1, 1, 1, 1]
    assert toptr[:len(pytest_toptr)] == pytest.approx(pytest_toptr)
    assert not ret_pass.str

def test_unit_cpuawkward_sort_float64_11():
    toptr = [123.0, 123.0, 123.0, 123.0, 123.0]
    toptr = (ctypes.c_double*len(toptr))(*toptr)
    toptr = [1, 1, 1, 1, 1]
    toptr = (ctypes.c_double*len(toptr))(*toptr)
    fromptr = [1, 0, 0, 1, 1]
    fromptr = (ctypes.c_double*len(fromptr))(*fromptr)
    offsets = [0, 2, 5]
    offsets = (ctypes.c_int64*len(offsets))(*offsets)
    offsetslength = 2
    length = 5
    ascending = True
    stable = True
    funcC = getattr(lib, 'awkward_sort_float64')
    ret_pass = funcC(toptr, fromptr, length, offsets, offsetslength, ascending, stable)
    pytest_toptr = [0, 1, 1, 1, 1]
    assert toptr[:len(pytest_toptr)] == pytest.approx(pytest_toptr)
    assert not ret_pass.str

def test_unit_cpuawkward_sort_float64_12():
    toptr = []
    toptr = (ctypes.c_double*len(toptr))(*toptr)
    fromptr = []
    fromptr = (ctypes.c_double*len(fromptr))(*fromptr)
    offsets = []
    offsets = (ctypes.c_int64*len(offsets))(*offsets)
    offsetslength = 0
    length = 1
    ascending = True
    stable = True
    funcC = getattr(lib, 'awkward_sort_float64')
    ret_pass = funcC(toptr, fromptr, length, offsets, offsetslength, ascending, stable)
    pytest_toptr = []
    assert toptr[:len(pytest_toptr)] == pytest.approx(pytest_toptr)
    assert not ret_pass.str

def test_unit_cpuawkward_sort_float64_13():
    toptr = [123.0, 123.0, 123.0, 123.0, 123.0, 123.0, 123.0]
    toptr = (ctypes.c_double*len(toptr))(*toptr)
    fromptr = [8, 6, 7, 5, 3, 0, 9]
    fromptr = (ctypes.c_double*len(fromptr))(*fromptr)
    offsets = [0, 3, 3, 7]
    offsets = (ctypes.c_int64*len(offsets))(*offsets)
    offsetslength = 4
    length = 7
    ascending = True
    stable = True
    funcC = getattr(lib, 'awkward_sort_float64')
    ret_pass = funcC(toptr, fromptr, length, offsets, offsetslength, ascending, stable)
    pytest_toptr = [6, 7, 8, 0, 3, 5, 9]
    assert toptr[:len(pytest_toptr)] == pytest.approx(pytest_toptr)
    assert not ret_pass.str

def test_unit_cpuawkward_sort_float64_14():
    toptr = [123.0, 123.0, 123.0, 123.0, 123.0, 123.0, 123.0]
    toptr = (ctypes.c_double*len(toptr))(*toptr)
    fromptr = [8, 6, 7, 5, 3, 0, 9]
    fromptr = (ctypes.c_double*len(fromptr))(*fromptr)
    offsets = [0, 3, 3, 7]
    offsets = (ctypes.c_int64*len(offsets))(*offsets)
    offsetslength = 4
    length = 7
    ascending = False
    stable = True
    funcC = getattr(lib, 'awkward_sort_float64')
    ret_pass = funcC(toptr, fromptr, length, offsets, offsetslength, ascending, stable)
    pytest_toptr = [8, 7, 6, 9, 5, 3, 0]
    assert toptr[:len(pytest_toptr)] == pytest.approx(pytest_toptr)
    assert not ret_pass.str

def test_unit_cpuawkward_sort_float64_15():
    toptr = [123.0, 123.0, 123.0, 123.0, 123.0, 123.0, 123.0]
    toptr = (ctypes.c_double*len(toptr))(*toptr)
    fromptr = [8, 6, 7, 5, 3, 0, 9]
    fromptr = (ctypes.c_double*len(fromptr))(*fromptr)
    offsets = [0, 3, 3, 7]
    offsets = (ctypes.c_int64*len(offsets))(*offsets)
    offsetslength = 4
    length = 7
    ascending = True
    stable = False
    funcC = getattr(lib, 'awkward_sort_float64')
    ret_pass = funcC(toptr, fromptr, length, offsets, offsetslength, ascending, stable)
    pytest_toptr = [6, 7, 8, 0, 3, 5, 9]
    assert toptr[:len(pytest_toptr)] == pytest.approx(pytest_toptr)
    assert not ret_pass.str

def test_unit_cpuawkward_sort_float64_16():
    toptr = [123.0, 123.0, 123.0, 123.0, 123.0, 123.0, 123.0]
    toptr = (ctypes.c_double*len(toptr))(*toptr)
    fromptr = [8, 6, 7, 5, 3, 0, 9]
    fromptr = (ctypes.c_double*len(fromptr))(*fromptr)
    offsets = [0, 3, 3, 7]
    offsets = (ctypes.c_int64*len(offsets))(*offsets)
    offsetslength = 4
    length = 7
    ascending = False
    stable = False
    funcC = getattr(lib, 'awkward_sort_float64')
    ret_pass = funcC(toptr, fromptr, length, offsets, offsetslength, ascending, stable)
    pytest_toptr = [8, 7, 6, 9, 5, 3, 0]
    assert toptr[:len(pytest_toptr)] == pytest.approx(pytest_toptr)
    assert not ret_pass.str

