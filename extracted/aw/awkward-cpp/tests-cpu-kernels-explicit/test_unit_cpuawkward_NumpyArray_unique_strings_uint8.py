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

def test_unit_cpuawkward_NumpyArray_unique_strings_uint8_1():
    toptr = []
    toptr = (ctypes.c_uint8*len(toptr))(*toptr)
    outoffsets = [123]
    outoffsets = (ctypes.c_int64*len(outoffsets))(*outoffsets)
    tolength = [123]
    tolength = (ctypes.c_int64*len(tolength))(*tolength)
    toptr = []
    toptr = (ctypes.c_uint8*len(toptr))(*toptr)
    offsets = [0]
    offsets = (ctypes.c_int64*len(offsets))(*offsets)
    offsetslength = 1
    funcC = getattr(lib, 'awkward_NumpyArray_unique_strings_uint8')
    ret_pass = funcC(toptr, offsets, offsetslength, outoffsets, tolength)
    pytest_toptr = []
    assert toptr[:len(pytest_toptr)] == pytest.approx(pytest_toptr)
    pytest_outoffsets = [0]
    assert outoffsets[:len(pytest_outoffsets)] == pytest.approx(pytest_outoffsets)
    pytest_tolength = [1]
    assert tolength[:len(pytest_tolength)] == pytest.approx(pytest_tolength)
    assert not ret_pass.str

def test_unit_cpuawkward_NumpyArray_unique_strings_uint8_2():
    toptr = []
    toptr = (ctypes.c_uint8*len(toptr))(*toptr)
    outoffsets = [123, 123, 123, 123]
    outoffsets = (ctypes.c_int64*len(outoffsets))(*outoffsets)
    tolength = [123]
    tolength = (ctypes.c_int64*len(tolength))(*tolength)
    toptr = []
    toptr = (ctypes.c_uint8*len(toptr))(*toptr)
    offsets = [0, 0, 0, 0]
    offsets = (ctypes.c_int64*len(offsets))(*offsets)
    offsetslength = 4
    funcC = getattr(lib, 'awkward_NumpyArray_unique_strings_uint8')
    ret_pass = funcC(toptr, offsets, offsetslength, outoffsets, tolength)
    pytest_toptr = []
    assert toptr[:len(pytest_toptr)] == pytest.approx(pytest_toptr)
    pytest_outoffsets = [0, 0, 123, 123]
    assert outoffsets[:len(pytest_outoffsets)] == pytest.approx(pytest_outoffsets)
    pytest_tolength = [2]
    assert tolength[:len(pytest_tolength)] == pytest.approx(pytest_tolength)
    assert not ret_pass.str

def test_unit_cpuawkward_NumpyArray_unique_strings_uint8_3():
    toptr = [123, 123, 123, 123, 123, 123, 123, 123, 123, 123]
    toptr = (ctypes.c_uint8*len(toptr))(*toptr)
    outoffsets = [123, 123, 123, 123, 123]
    outoffsets = (ctypes.c_int64*len(outoffsets))(*outoffsets)
    tolength = [123]
    tolength = (ctypes.c_int64*len(tolength))(*tolength)
    toptr = [97, 0, 98, 97, 0, 98, 97, 0, 99, 255]
    toptr = (ctypes.c_uint8*len(toptr))(*toptr)
    offsets = [0, 3, 6, 9, 10]
    offsets = (ctypes.c_int64*len(offsets))(*offsets)
    offsetslength = 5
    funcC = getattr(lib, 'awkward_NumpyArray_unique_strings_uint8')
    ret_pass = funcC(toptr, offsets, offsetslength, outoffsets, tolength)
    pytest_toptr = [97, 0, 98, 97, 0, 99, 255, 0, 99, 255]
    assert toptr[:len(pytest_toptr)] == pytest.approx(pytest_toptr)
    pytest_outoffsets = [0, 3, 6, 7, 123]
    assert outoffsets[:len(pytest_outoffsets)] == pytest.approx(pytest_outoffsets)
    pytest_tolength = [4]
    assert tolength[:len(pytest_tolength)] == pytest.approx(pytest_tolength)
    assert not ret_pass.str

def test_unit_cpuawkward_NumpyArray_unique_strings_uint8_4():
    toptr = [123, 123, 123, 123, 123]
    toptr = (ctypes.c_uint8*len(toptr))(*toptr)
    outoffsets = [123, 123, 123, 123, 123, 123]
    outoffsets = (ctypes.c_int64*len(outoffsets))(*outoffsets)
    tolength = [123]
    tolength = (ctypes.c_int64*len(tolength))(*tolength)
    toptr = [97, 97, 98, 98, 99]
    toptr = (ctypes.c_uint8*len(toptr))(*toptr)
    offsets = [0, 1, 2, 3, 4, 5]
    offsets = (ctypes.c_int64*len(offsets))(*offsets)
    offsetslength = 6
    funcC = getattr(lib, 'awkward_NumpyArray_unique_strings_uint8')
    ret_pass = funcC(toptr, offsets, offsetslength, outoffsets, tolength)
    pytest_toptr = [97, 98, 99, 98, 99]
    assert toptr[:len(pytest_toptr)] == pytest.approx(pytest_toptr)
    pytest_outoffsets = [0, 1, 2, 3, 123, 123]
    assert outoffsets[:len(pytest_outoffsets)] == pytest.approx(pytest_outoffsets)
    pytest_tolength = [4]
    assert tolength[:len(pytest_tolength)] == pytest.approx(pytest_tolength)
    assert not ret_pass.str

