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

def test_unit_cpuawkward_NumpyArray_utf8_to_utf32_padded_uint32_1():
    toptr = []
    toptr = (ctypes.c_uint32*len(toptr))(*toptr)
    fromptr = []
    fromptr = (ctypes.c_uint8*len(fromptr))(*fromptr)
    fromoffsets = [0]
    fromoffsets = (ctypes.c_uint32*len(fromoffsets))(*fromoffsets)
    offsetslength = 1
    maxcodepoints = 0
    funcC = getattr(lib, 'awkward_NumpyArray_utf8_to_utf32_padded_uint32')
    ret_pass = funcC(fromptr, fromoffsets, offsetslength, maxcodepoints, toptr)
    pytest_toptr = []
    assert toptr[:len(pytest_toptr)] == pytest.approx(pytest_toptr)
    assert not ret_pass.str

def test_unit_cpuawkward_NumpyArray_utf8_to_utf32_padded_uint32_2():
    toptr = []
    toptr = (ctypes.c_uint32*len(toptr))(*toptr)
    fromptr = []
    fromptr = (ctypes.c_uint8*len(fromptr))(*fromptr)
    fromoffsets = [0, 0]
    fromoffsets = (ctypes.c_uint32*len(fromoffsets))(*fromoffsets)
    offsetslength = 2
    maxcodepoints = 0
    funcC = getattr(lib, 'awkward_NumpyArray_utf8_to_utf32_padded_uint32')
    ret_pass = funcC(fromptr, fromoffsets, offsetslength, maxcodepoints, toptr)
    pytest_toptr = []
    assert toptr[:len(pytest_toptr)] == pytest.approx(pytest_toptr)
    assert not ret_pass.str

def test_unit_cpuawkward_NumpyArray_utf8_to_utf32_padded_uint32_3():
    toptr = [123, 123, 123, 123, 123, 123, 123, 123, 123, 123, 123, 123, 123, 123, 123, 123, 123, 123]
    toptr = (ctypes.c_uint32*len(toptr))(*toptr)
    fromptr = [120, 120, 120, 97, 195, 169, 230, 151, 165, 230, 156, 172, 240, 159, 152, 128, 97, 0, 98]
    fromptr = (ctypes.c_uint8*len(fromptr))(*fromptr)
    fromoffsets = [3, 4, 6, 12, 16, 19, 19]
    fromoffsets = (ctypes.c_uint32*len(fromoffsets))(*fromoffsets)
    offsetslength = 7
    maxcodepoints = 3
    funcC = getattr(lib, 'awkward_NumpyArray_utf8_to_utf32_padded_uint32')
    ret_pass = funcC(fromptr, fromoffsets, offsetslength, maxcodepoints, toptr)
    pytest_toptr = [97, 0, 0, 233, 0, 0, 26085, 26412, 0, 128512, 0, 0, 97, 0, 98, 0, 0, 0]
    assert toptr[:len(pytest_toptr)] == pytest.approx(pytest_toptr)
    assert not ret_pass.str

def test_unit_cpuawkward_NumpyArray_utf8_to_utf32_padded_uint32_4():
    toptr = [123, 123]
    toptr = (ctypes.c_uint32*len(toptr))(*toptr)
    fromptr = [97, 128]
    fromptr = (ctypes.c_uint8*len(fromptr))(*fromptr)
    fromoffsets = [0, 2]
    fromoffsets = (ctypes.c_uint32*len(fromoffsets))(*fromoffsets)
    offsetslength = 2
    maxcodepoints = 2
    funcC = getattr(lib, 'awkward_NumpyArray_utf8_to_utf32_padded_uint32')
    ret_pass = funcC(fromptr, fromoffsets, offsetslength, maxcodepoints, toptr)
    pytest_toptr = [97, 65533]
    assert toptr[:len(pytest_toptr)] == pytest.approx(pytest_toptr)
    assert not ret_pass.str

def test_unit_cpuawkward_NumpyArray_utf8_to_utf32_padded_uint32_5():
    toptr = [123, 123, 123, 123, 123, 123]
    toptr = (ctypes.c_uint32*len(toptr))(*toptr)
    fromptr = [97, 195, 98, 99, 100]
    fromptr = (ctypes.c_uint8*len(fromptr))(*fromptr)
    fromoffsets = [0, 2, 4, 5]
    fromoffsets = (ctypes.c_uint32*len(fromoffsets))(*fromoffsets)
    offsetslength = 4
    maxcodepoints = 2
    funcC = getattr(lib, 'awkward_NumpyArray_utf8_to_utf32_padded_uint32')
    ret_pass = funcC(fromptr, fromoffsets, offsetslength, maxcodepoints, toptr)
    pytest_toptr = [97, 65533, 98, 99, 100, 0]
    assert toptr[:len(pytest_toptr)] == pytest.approx(pytest_toptr)
    assert not ret_pass.str

def test_unit_cpuawkward_NumpyArray_utf8_to_utf32_padded_uint32_6():
    toptr = [123, 123, 123, 123, 123, 123, 123, 123, 123]
    toptr = (ctypes.c_uint32*len(toptr))(*toptr)
    fromptr = [230, 151, 120, 121, 122]
    fromptr = (ctypes.c_uint8*len(fromptr))(*fromptr)
    fromoffsets = [0, 2, 5, 5]
    fromoffsets = (ctypes.c_uint32*len(fromoffsets))(*fromoffsets)
    offsetslength = 4
    maxcodepoints = 3
    funcC = getattr(lib, 'awkward_NumpyArray_utf8_to_utf32_padded_uint32')
    ret_pass = funcC(fromptr, fromoffsets, offsetslength, maxcodepoints, toptr)
    pytest_toptr = [65533, 0, 0, 120, 121, 122, 0, 0, 0]
    assert toptr[:len(pytest_toptr)] == pytest.approx(pytest_toptr)
    assert not ret_pass.str

def test_unit_cpuawkward_NumpyArray_utf8_to_utf32_padded_uint32_7():
    toptr = [123, 123, 123, 123]
    toptr = (ctypes.c_uint32*len(toptr))(*toptr)
    fromptr = [97, 98, 99, 240, 159, 152]
    fromptr = (ctypes.c_uint8*len(fromptr))(*fromptr)
    fromoffsets = [0, 2, 6]
    fromoffsets = (ctypes.c_uint32*len(fromoffsets))(*fromoffsets)
    offsetslength = 3
    maxcodepoints = 2
    funcC = getattr(lib, 'awkward_NumpyArray_utf8_to_utf32_padded_uint32')
    ret_pass = funcC(fromptr, fromoffsets, offsetslength, maxcodepoints, toptr)
    pytest_toptr = [97, 98, 99, 65533]
    assert toptr[:len(pytest_toptr)] == pytest.approx(pytest_toptr)
    assert not ret_pass.str

def test_unit_cpuawkward_NumpyArray_utf8_to_utf32_padded_uint32_8():
    toptr = [123, 123, 123, 123, 123, 123]
    toptr = (ctypes.c_uint32*len(toptr))(*toptr)
    fromptr = [97, 255, 98, 128, 191]
    fromptr = (ctypes.c_uint8*len(fromptr))(*fromptr)
    fromoffsets = [0, 3, 5]
    fromoffsets = (ctypes.c_uint32*len(fromoffsets))(*fromoffsets)
    offsetslength = 3
    maxcodepoints = 3
    funcC = getattr(lib, 'awkward_NumpyArray_utf8_to_utf32_padded_uint32')
    ret_pass = funcC(fromptr, fromoffsets, offsetslength, maxcodepoints, toptr)
    pytest_toptr = [97, 65533, 98, 65533, 65533, 0]
    assert toptr[:len(pytest_toptr)] == pytest.approx(pytest_toptr)
    assert not ret_pass.str

