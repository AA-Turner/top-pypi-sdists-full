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

def test_unit_cpuawkward_NumpyArray_sort_asstrings_uint8_1():
    toptr = []
    toptr = (ctypes.c_uint8*len(toptr))(*toptr)
    outoffsets = [123]
    outoffsets = (ctypes.c_int64*len(outoffsets))(*outoffsets)
    fromptr = [120, 120, 122, 122]
    fromptr = (ctypes.c_uint8*len(fromptr))(*fromptr)
    offsets = [2]
    offsets = (ctypes.c_int64*len(offsets))(*offsets)
    offsetslength = 1
    ascending = True
    stable = True
    funcC = getattr(lib, 'awkward_NumpyArray_sort_asstrings_uint8')
    ret_pass = funcC(toptr, fromptr, offsets, offsetslength, outoffsets, ascending, stable)
    pytest_toptr = []
    assert toptr[:len(pytest_toptr)] == pytest.approx(pytest_toptr)
    pytest_outoffsets = [0]
    assert outoffsets[:len(pytest_outoffsets)] == pytest.approx(pytest_outoffsets)
    assert not ret_pass.str

def test_unit_cpuawkward_NumpyArray_sort_asstrings_uint8_2():
    toptr = [123, 123, 123, 123, 123, 123, 123, 123, 123, 123]
    toptr = (ctypes.c_uint8*len(toptr))(*toptr)
    outoffsets = [123, 123, 123, 123, 123, 123, 123, 123]
    outoffsets = (ctypes.c_int64*len(outoffsets))(*outoffsets)
    fromptr = [120, 120, 97, 0, 99, 97, 0, 98, 97, 255, 128, 97, 122, 122]
    fromptr = (ctypes.c_uint8*len(fromptr))(*fromptr)
    offsets = [2, 5, 8, 9, 9, 10, 11, 12]
    offsets = (ctypes.c_int64*len(offsets))(*offsets)
    offsetslength = 8
    ascending = True
    stable = True
    funcC = getattr(lib, 'awkward_NumpyArray_sort_asstrings_uint8')
    ret_pass = funcC(toptr, fromptr, offsets, offsetslength, outoffsets, ascending, stable)
    pytest_toptr = [97, 97, 97, 0, 98, 97, 0, 99, 128, 255]
    assert toptr[:len(pytest_toptr)] == pytest.approx(pytest_toptr)
    pytest_outoffsets = [0, 0, 1, 2, 5, 8, 9, 10]
    assert outoffsets[:len(pytest_outoffsets)] == pytest.approx(pytest_outoffsets)
    assert not ret_pass.str

def test_unit_cpuawkward_NumpyArray_sort_asstrings_uint8_3():
    toptr = []
    toptr = (ctypes.c_uint8*len(toptr))(*toptr)
    outoffsets = [123]
    outoffsets = (ctypes.c_int64*len(outoffsets))(*outoffsets)
    fromptr = [120, 120, 122, 122]
    fromptr = (ctypes.c_uint8*len(fromptr))(*fromptr)
    offsets = [2]
    offsets = (ctypes.c_int64*len(offsets))(*offsets)
    offsetslength = 1
    ascending = False
    stable = True
    funcC = getattr(lib, 'awkward_NumpyArray_sort_asstrings_uint8')
    ret_pass = funcC(toptr, fromptr, offsets, offsetslength, outoffsets, ascending, stable)
    pytest_toptr = []
    assert toptr[:len(pytest_toptr)] == pytest.approx(pytest_toptr)
    pytest_outoffsets = [0]
    assert outoffsets[:len(pytest_outoffsets)] == pytest.approx(pytest_outoffsets)
    assert not ret_pass.str

def test_unit_cpuawkward_NumpyArray_sort_asstrings_uint8_4():
    toptr = [123, 123, 123, 123, 123, 123, 123, 123, 123, 123]
    toptr = (ctypes.c_uint8*len(toptr))(*toptr)
    outoffsets = [123, 123, 123, 123, 123, 123, 123, 123]
    outoffsets = (ctypes.c_int64*len(outoffsets))(*outoffsets)
    fromptr = [120, 120, 97, 0, 99, 97, 0, 98, 97, 255, 128, 97, 122, 122]
    fromptr = (ctypes.c_uint8*len(fromptr))(*fromptr)
    offsets = [2, 5, 8, 9, 9, 10, 11, 12]
    offsets = (ctypes.c_int64*len(offsets))(*offsets)
    offsetslength = 8
    ascending = False
    stable = True
    funcC = getattr(lib, 'awkward_NumpyArray_sort_asstrings_uint8')
    ret_pass = funcC(toptr, fromptr, offsets, offsetslength, outoffsets, ascending, stable)
    pytest_toptr = [255, 128, 97, 0, 99, 97, 0, 98, 97, 97]
    assert toptr[:len(pytest_toptr)] == pytest.approx(pytest_toptr)
    pytest_outoffsets = [0, 1, 2, 5, 8, 9, 10, 10]
    assert outoffsets[:len(pytest_outoffsets)] == pytest.approx(pytest_outoffsets)
    assert not ret_pass.str

