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

def test_unit_cpuawkward_NumpyArray_prepare_utf8_to_utf32_padded_uint32_1():
    outmaxcodepoints = [123]
    outmaxcodepoints = (ctypes.c_int64*len(outmaxcodepoints))(*outmaxcodepoints)
    fromptr = []
    fromptr = (ctypes.c_uint8*len(fromptr))(*fromptr)
    fromoffsets = [0]
    fromoffsets = (ctypes.c_uint32*len(fromoffsets))(*fromoffsets)
    offsetslength = 1
    funcC = getattr(lib, 'awkward_NumpyArray_prepare_utf8_to_utf32_padded_uint32')
    ret_pass = funcC(fromptr, fromoffsets, offsetslength, outmaxcodepoints)
    pytest_outmaxcodepoints = [0]
    assert outmaxcodepoints[:len(pytest_outmaxcodepoints)] == pytest.approx(pytest_outmaxcodepoints)
    assert not ret_pass.str

def test_unit_cpuawkward_NumpyArray_prepare_utf8_to_utf32_padded_uint32_2():
    outmaxcodepoints = [123]
    outmaxcodepoints = (ctypes.c_int64*len(outmaxcodepoints))(*outmaxcodepoints)
    fromptr = []
    fromptr = (ctypes.c_uint8*len(fromptr))(*fromptr)
    fromoffsets = [0, 0]
    fromoffsets = (ctypes.c_uint32*len(fromoffsets))(*fromoffsets)
    offsetslength = 2
    funcC = getattr(lib, 'awkward_NumpyArray_prepare_utf8_to_utf32_padded_uint32')
    ret_pass = funcC(fromptr, fromoffsets, offsetslength, outmaxcodepoints)
    pytest_outmaxcodepoints = [0]
    assert outmaxcodepoints[:len(pytest_outmaxcodepoints)] == pytest.approx(pytest_outmaxcodepoints)
    assert not ret_pass.str

def test_unit_cpuawkward_NumpyArray_prepare_utf8_to_utf32_padded_uint32_3():
    outmaxcodepoints = [123]
    outmaxcodepoints = (ctypes.c_int64*len(outmaxcodepoints))(*outmaxcodepoints)
    fromptr = [120, 120, 120, 97, 195, 169, 230, 151, 165, 230, 156, 172, 240, 159, 152, 128, 97, 0, 98]
    fromptr = (ctypes.c_uint8*len(fromptr))(*fromptr)
    fromoffsets = [3, 4, 6, 12, 16, 19, 19]
    fromoffsets = (ctypes.c_uint32*len(fromoffsets))(*fromoffsets)
    offsetslength = 7
    funcC = getattr(lib, 'awkward_NumpyArray_prepare_utf8_to_utf32_padded_uint32')
    ret_pass = funcC(fromptr, fromoffsets, offsetslength, outmaxcodepoints)
    pytest_outmaxcodepoints = [3]
    assert outmaxcodepoints[:len(pytest_outmaxcodepoints)] == pytest.approx(pytest_outmaxcodepoints)
    assert not ret_pass.str

def test_unit_cpuawkward_NumpyArray_prepare_utf8_to_utf32_padded_uint32_4():
    outmaxcodepoints = [123]
    outmaxcodepoints = (ctypes.c_int64*len(outmaxcodepoints))(*outmaxcodepoints)
    fromptr = [97, 128]
    fromptr = (ctypes.c_uint8*len(fromptr))(*fromptr)
    fromoffsets = [0, 2]
    fromoffsets = (ctypes.c_uint32*len(fromoffsets))(*fromoffsets)
    offsetslength = 2
    funcC = getattr(lib, 'awkward_NumpyArray_prepare_utf8_to_utf32_padded_uint32')
    ret_pass = funcC(fromptr, fromoffsets, offsetslength, outmaxcodepoints)
    pytest_outmaxcodepoints = [2]
    assert outmaxcodepoints[:len(pytest_outmaxcodepoints)] == pytest.approx(pytest_outmaxcodepoints)
    assert not ret_pass.str

def test_unit_cpuawkward_NumpyArray_prepare_utf8_to_utf32_padded_uint32_5():
    outmaxcodepoints = [123]
    outmaxcodepoints = (ctypes.c_int64*len(outmaxcodepoints))(*outmaxcodepoints)
    fromptr = [97, 195, 98, 99, 100]
    fromptr = (ctypes.c_uint8*len(fromptr))(*fromptr)
    fromoffsets = [0, 2, 4, 5]
    fromoffsets = (ctypes.c_uint32*len(fromoffsets))(*fromoffsets)
    offsetslength = 4
    funcC = getattr(lib, 'awkward_NumpyArray_prepare_utf8_to_utf32_padded_uint32')
    ret_pass = funcC(fromptr, fromoffsets, offsetslength, outmaxcodepoints)
    pytest_outmaxcodepoints = [2]
    assert outmaxcodepoints[:len(pytest_outmaxcodepoints)] == pytest.approx(pytest_outmaxcodepoints)
    assert not ret_pass.str

def test_unit_cpuawkward_NumpyArray_prepare_utf8_to_utf32_padded_uint32_6():
    outmaxcodepoints = [123]
    outmaxcodepoints = (ctypes.c_int64*len(outmaxcodepoints))(*outmaxcodepoints)
    fromptr = [230, 151, 120, 121, 122]
    fromptr = (ctypes.c_uint8*len(fromptr))(*fromptr)
    fromoffsets = [0, 2, 5, 5]
    fromoffsets = (ctypes.c_uint32*len(fromoffsets))(*fromoffsets)
    offsetslength = 4
    funcC = getattr(lib, 'awkward_NumpyArray_prepare_utf8_to_utf32_padded_uint32')
    ret_pass = funcC(fromptr, fromoffsets, offsetslength, outmaxcodepoints)
    pytest_outmaxcodepoints = [3]
    assert outmaxcodepoints[:len(pytest_outmaxcodepoints)] == pytest.approx(pytest_outmaxcodepoints)
    assert not ret_pass.str

def test_unit_cpuawkward_NumpyArray_prepare_utf8_to_utf32_padded_uint32_7():
    outmaxcodepoints = [123]
    outmaxcodepoints = (ctypes.c_int64*len(outmaxcodepoints))(*outmaxcodepoints)
    fromptr = [97, 98, 99, 240, 159, 152]
    fromptr = (ctypes.c_uint8*len(fromptr))(*fromptr)
    fromoffsets = [0, 2, 6]
    fromoffsets = (ctypes.c_uint32*len(fromoffsets))(*fromoffsets)
    offsetslength = 3
    funcC = getattr(lib, 'awkward_NumpyArray_prepare_utf8_to_utf32_padded_uint32')
    ret_pass = funcC(fromptr, fromoffsets, offsetslength, outmaxcodepoints)
    pytest_outmaxcodepoints = [2]
    assert outmaxcodepoints[:len(pytest_outmaxcodepoints)] == pytest.approx(pytest_outmaxcodepoints)
    assert not ret_pass.str

def test_unit_cpuawkward_NumpyArray_prepare_utf8_to_utf32_padded_uint32_8():
    outmaxcodepoints = [123]
    outmaxcodepoints = (ctypes.c_int64*len(outmaxcodepoints))(*outmaxcodepoints)
    fromptr = [97, 255, 98, 128, 191]
    fromptr = (ctypes.c_uint8*len(fromptr))(*fromptr)
    fromoffsets = [0, 3, 5]
    fromoffsets = (ctypes.c_uint32*len(fromoffsets))(*fromoffsets)
    offsetslength = 3
    funcC = getattr(lib, 'awkward_NumpyArray_prepare_utf8_to_utf32_padded_uint32')
    ret_pass = funcC(fromptr, fromoffsets, offsetslength, outmaxcodepoints)
    pytest_outmaxcodepoints = [3]
    assert outmaxcodepoints[:len(pytest_outmaxcodepoints)] == pytest.approx(pytest_outmaxcodepoints)
    assert not ret_pass.str

