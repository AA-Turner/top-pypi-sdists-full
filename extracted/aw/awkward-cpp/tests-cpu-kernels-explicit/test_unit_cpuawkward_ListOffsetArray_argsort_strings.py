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

def test_unit_cpuawkward_ListOffsetArray_argsort_strings_1():
    tocarry = [123, 123, 123, 123, 123, 123]
    tocarry = (ctypes.c_int64*len(tocarry))(*tocarry)
    offsets = [0, 3, 3, 6]
    offsets = (ctypes.c_int64*len(offsets))(*offsets)
    outlength = 3
    stringdata = [97, 0, 99, 97, 0, 98, 97, 0, 0, 122, 0, 97]
    stringdata = (ctypes.c_uint8*len(stringdata))(*stringdata)
    stringstarts = [0, 3, 6, 8, 8, 10]
    stringstarts = (ctypes.c_int64*len(stringstarts))(*stringstarts)
    stringstops = [3, 6, 8, 8, 10, 12]
    stringstops = (ctypes.c_int64*len(stringstops))(*stringstops)
    is_stable = True
    is_ascending = True
    is_local = True
    funcC = getattr(lib, 'awkward_ListOffsetArray_argsort_strings')
    ret_pass = funcC(tocarry, offsets, outlength, stringdata, stringstarts, stringstops, is_stable, is_ascending, is_local)
    pytest_tocarry = [2, 1, 0, 0, 2, 1]
    assert tocarry[:len(pytest_tocarry)] == pytest.approx(pytest_tocarry)
    assert not ret_pass.str

def test_unit_cpuawkward_ListOffsetArray_argsort_strings_2():
    tocarry = [123, 123, 123, 123, 123, 123]
    tocarry = (ctypes.c_int64*len(tocarry))(*tocarry)
    offsets = [0, 3, 3, 6]
    offsets = (ctypes.c_int64*len(offsets))(*offsets)
    outlength = 3
    stringdata = [97, 0, 99, 97, 0, 98, 97, 0, 0, 122, 0, 97]
    stringdata = (ctypes.c_uint8*len(stringdata))(*stringdata)
    stringstarts = [0, 3, 6, 8, 8, 10]
    stringstarts = (ctypes.c_int64*len(stringstarts))(*stringstarts)
    stringstops = [3, 6, 8, 8, 10, 12]
    stringstops = (ctypes.c_int64*len(stringstops))(*stringstops)
    is_stable = False
    is_ascending = True
    is_local = True
    funcC = getattr(lib, 'awkward_ListOffsetArray_argsort_strings')
    ret_pass = funcC(tocarry, offsets, outlength, stringdata, stringstarts, stringstops, is_stable, is_ascending, is_local)
    pytest_tocarry = [2, 1, 0, 0, 2, 1]
    assert tocarry[:len(pytest_tocarry)] == pytest.approx(pytest_tocarry)
    assert not ret_pass.str

def test_unit_cpuawkward_ListOffsetArray_argsort_strings_3():
    tocarry = [123, 123, 123, 123, 123, 123]
    tocarry = (ctypes.c_int64*len(tocarry))(*tocarry)
    offsets = [0, 3, 3, 6]
    offsets = (ctypes.c_int64*len(offsets))(*offsets)
    outlength = 3
    stringdata = [97, 0, 99, 97, 0, 98, 97, 0, 0, 122, 0, 97]
    stringdata = (ctypes.c_uint8*len(stringdata))(*stringdata)
    stringstarts = [0, 3, 6, 8, 8, 10]
    stringstarts = (ctypes.c_int64*len(stringstarts))(*stringstarts)
    stringstops = [3, 6, 8, 8, 10, 12]
    stringstops = (ctypes.c_int64*len(stringstops))(*stringstops)
    is_stable = True
    is_ascending = True
    is_local = False
    funcC = getattr(lib, 'awkward_ListOffsetArray_argsort_strings')
    ret_pass = funcC(tocarry, offsets, outlength, stringdata, stringstarts, stringstops, is_stable, is_ascending, is_local)
    pytest_tocarry = [2, 1, 0, 3, 5, 4]
    assert tocarry[:len(pytest_tocarry)] == pytest.approx(pytest_tocarry)
    assert not ret_pass.str

def test_unit_cpuawkward_ListOffsetArray_argsort_strings_4():
    tocarry = [123, 123, 123, 123, 123, 123]
    tocarry = (ctypes.c_int64*len(tocarry))(*tocarry)
    offsets = [0, 3, 3, 6]
    offsets = (ctypes.c_int64*len(offsets))(*offsets)
    outlength = 3
    stringdata = [97, 0, 99, 97, 0, 98, 97, 0, 0, 122, 0, 97]
    stringdata = (ctypes.c_uint8*len(stringdata))(*stringdata)
    stringstarts = [0, 3, 6, 8, 8, 10]
    stringstarts = (ctypes.c_int64*len(stringstarts))(*stringstarts)
    stringstops = [3, 6, 8, 8, 10, 12]
    stringstops = (ctypes.c_int64*len(stringstops))(*stringstops)
    is_stable = False
    is_ascending = True
    is_local = False
    funcC = getattr(lib, 'awkward_ListOffsetArray_argsort_strings')
    ret_pass = funcC(tocarry, offsets, outlength, stringdata, stringstarts, stringstops, is_stable, is_ascending, is_local)
    pytest_tocarry = [2, 1, 0, 3, 5, 4]
    assert tocarry[:len(pytest_tocarry)] == pytest.approx(pytest_tocarry)
    assert not ret_pass.str

def test_unit_cpuawkward_ListOffsetArray_argsort_strings_5():
    tocarry = [123, 123, 123, 123, 123, 123]
    tocarry = (ctypes.c_int64*len(tocarry))(*tocarry)
    offsets = [0, 3, 3, 6]
    offsets = (ctypes.c_int64*len(offsets))(*offsets)
    outlength = 3
    stringdata = [97, 0, 99, 97, 0, 98, 97, 0, 0, 122, 0, 97]
    stringdata = (ctypes.c_uint8*len(stringdata))(*stringdata)
    stringstarts = [0, 3, 6, 8, 8, 10]
    stringstarts = (ctypes.c_int64*len(stringstarts))(*stringstarts)
    stringstops = [3, 6, 8, 8, 10, 12]
    stringstops = (ctypes.c_int64*len(stringstops))(*stringstops)
    is_stable = True
    is_ascending = False
    is_local = True
    funcC = getattr(lib, 'awkward_ListOffsetArray_argsort_strings')
    ret_pass = funcC(tocarry, offsets, outlength, stringdata, stringstarts, stringstops, is_stable, is_ascending, is_local)
    pytest_tocarry = [0, 1, 2, 1, 2, 0]
    assert tocarry[:len(pytest_tocarry)] == pytest.approx(pytest_tocarry)
    assert not ret_pass.str

def test_unit_cpuawkward_ListOffsetArray_argsort_strings_6():
    tocarry = [123, 123, 123, 123, 123, 123]
    tocarry = (ctypes.c_int64*len(tocarry))(*tocarry)
    offsets = [0, 3, 3, 6]
    offsets = (ctypes.c_int64*len(offsets))(*offsets)
    outlength = 3
    stringdata = [97, 0, 99, 97, 0, 98, 97, 0, 0, 122, 0, 97]
    stringdata = (ctypes.c_uint8*len(stringdata))(*stringdata)
    stringstarts = [0, 3, 6, 8, 8, 10]
    stringstarts = (ctypes.c_int64*len(stringstarts))(*stringstarts)
    stringstops = [3, 6, 8, 8, 10, 12]
    stringstops = (ctypes.c_int64*len(stringstops))(*stringstops)
    is_stable = False
    is_ascending = False
    is_local = True
    funcC = getattr(lib, 'awkward_ListOffsetArray_argsort_strings')
    ret_pass = funcC(tocarry, offsets, outlength, stringdata, stringstarts, stringstops, is_stable, is_ascending, is_local)
    pytest_tocarry = [0, 1, 2, 1, 2, 0]
    assert tocarry[:len(pytest_tocarry)] == pytest.approx(pytest_tocarry)
    assert not ret_pass.str

def test_unit_cpuawkward_ListOffsetArray_argsort_strings_7():
    tocarry = [123, 123, 123, 123, 123, 123]
    tocarry = (ctypes.c_int64*len(tocarry))(*tocarry)
    offsets = [0, 3, 3, 6]
    offsets = (ctypes.c_int64*len(offsets))(*offsets)
    outlength = 3
    stringdata = [97, 0, 99, 97, 0, 98, 97, 0, 0, 122, 0, 97]
    stringdata = (ctypes.c_uint8*len(stringdata))(*stringdata)
    stringstarts = [0, 3, 6, 8, 8, 10]
    stringstarts = (ctypes.c_int64*len(stringstarts))(*stringstarts)
    stringstops = [3, 6, 8, 8, 10, 12]
    stringstops = (ctypes.c_int64*len(stringstops))(*stringstops)
    is_stable = True
    is_ascending = False
    is_local = False
    funcC = getattr(lib, 'awkward_ListOffsetArray_argsort_strings')
    ret_pass = funcC(tocarry, offsets, outlength, stringdata, stringstarts, stringstops, is_stable, is_ascending, is_local)
    pytest_tocarry = [0, 1, 2, 4, 5, 3]
    assert tocarry[:len(pytest_tocarry)] == pytest.approx(pytest_tocarry)
    assert not ret_pass.str

def test_unit_cpuawkward_ListOffsetArray_argsort_strings_8():
    tocarry = [123, 123, 123, 123, 123, 123]
    tocarry = (ctypes.c_int64*len(tocarry))(*tocarry)
    offsets = [0, 3, 3, 6]
    offsets = (ctypes.c_int64*len(offsets))(*offsets)
    outlength = 3
    stringdata = [97, 0, 99, 97, 0, 98, 97, 0, 0, 122, 0, 97]
    stringdata = (ctypes.c_uint8*len(stringdata))(*stringdata)
    stringstarts = [0, 3, 6, 8, 8, 10]
    stringstarts = (ctypes.c_int64*len(stringstarts))(*stringstarts)
    stringstops = [3, 6, 8, 8, 10, 12]
    stringstops = (ctypes.c_int64*len(stringstops))(*stringstops)
    is_stable = False
    is_ascending = False
    is_local = False
    funcC = getattr(lib, 'awkward_ListOffsetArray_argsort_strings')
    ret_pass = funcC(tocarry, offsets, outlength, stringdata, stringstarts, stringstops, is_stable, is_ascending, is_local)
    pytest_tocarry = [0, 1, 2, 4, 5, 3]
    assert tocarry[:len(pytest_tocarry)] == pytest.approx(pytest_tocarry)
    assert not ret_pass.str

def test_unit_cpuawkward_ListOffsetArray_argsort_strings_9():
    tocarry = []
    tocarry = (ctypes.c_int64*len(tocarry))(*tocarry)
    offsets = [0]
    offsets = (ctypes.c_int64*len(offsets))(*offsets)
    outlength = 0
    stringdata = []
    stringdata = (ctypes.c_uint8*len(stringdata))(*stringdata)
    stringstarts = []
    stringstarts = (ctypes.c_int64*len(stringstarts))(*stringstarts)
    stringstops = []
    stringstops = (ctypes.c_int64*len(stringstops))(*stringstops)
    is_stable = True
    is_ascending = True
    is_local = True
    funcC = getattr(lib, 'awkward_ListOffsetArray_argsort_strings')
    ret_pass = funcC(tocarry, offsets, outlength, stringdata, stringstarts, stringstops, is_stable, is_ascending, is_local)
    pytest_tocarry = []
    assert tocarry[:len(pytest_tocarry)] == pytest.approx(pytest_tocarry)
    assert not ret_pass.str

def test_unit_cpuawkward_ListOffsetArray_argsort_strings_10():
    tocarry = []
    tocarry = (ctypes.c_int64*len(tocarry))(*tocarry)
    offsets = [0, 0, 0, 0]
    offsets = (ctypes.c_int64*len(offsets))(*offsets)
    outlength = 3
    stringdata = []
    stringdata = (ctypes.c_uint8*len(stringdata))(*stringdata)
    stringstarts = []
    stringstarts = (ctypes.c_int64*len(stringstarts))(*stringstarts)
    stringstops = []
    stringstops = (ctypes.c_int64*len(stringstops))(*stringstops)
    is_stable = True
    is_ascending = True
    is_local = True
    funcC = getattr(lib, 'awkward_ListOffsetArray_argsort_strings')
    ret_pass = funcC(tocarry, offsets, outlength, stringdata, stringstarts, stringstops, is_stable, is_ascending, is_local)
    pytest_tocarry = []
    assert tocarry[:len(pytest_tocarry)] == pytest.approx(pytest_tocarry)
    assert not ret_pass.str

def test_unit_cpuawkward_ListOffsetArray_argsort_strings_11():
    tocarry = []
    tocarry = (ctypes.c_int64*len(tocarry))(*tocarry)
    offsets = [0]
    offsets = (ctypes.c_int64*len(offsets))(*offsets)
    outlength = 0
    stringdata = [120, 120, 122, 122]
    stringdata = (ctypes.c_uint8*len(stringdata))(*stringdata)
    stringstarts = []
    stringstarts = (ctypes.c_int64*len(stringstarts))(*stringstarts)
    stringstops = []
    stringstops = (ctypes.c_int64*len(stringstops))(*stringstops)
    is_stable = True
    is_ascending = True
    is_local = True
    funcC = getattr(lib, 'awkward_ListOffsetArray_argsort_strings')
    ret_pass = funcC(tocarry, offsets, outlength, stringdata, stringstarts, stringstops, is_stable, is_ascending, is_local)
    pytest_tocarry = []
    assert tocarry[:len(pytest_tocarry)] == pytest.approx(pytest_tocarry)
    assert not ret_pass.str

def test_unit_cpuawkward_ListOffsetArray_argsort_strings_12():
    tocarry = [123, 123, 123, 123, 123, 123, 123]
    tocarry = (ctypes.c_int64*len(tocarry))(*tocarry)
    offsets = [0, 7]
    offsets = (ctypes.c_int64*len(offsets))(*offsets)
    outlength = 1
    stringdata = [120, 120, 97, 0, 99, 97, 0, 98, 97, 255, 128, 97, 122, 122]
    stringdata = (ctypes.c_uint8*len(stringdata))(*stringdata)
    stringstarts = [2, 5, 8, 9, 9, 10, 11]
    stringstarts = (ctypes.c_int64*len(stringstarts))(*stringstarts)
    stringstops = [5, 8, 9, 9, 10, 11, 12]
    stringstops = (ctypes.c_int64*len(stringstops))(*stringstops)
    is_stable = True
    is_ascending = True
    is_local = True
    funcC = getattr(lib, 'awkward_ListOffsetArray_argsort_strings')
    ret_pass = funcC(tocarry, offsets, outlength, stringdata, stringstarts, stringstops, is_stable, is_ascending, is_local)
    pytest_tocarry = [3, 2, 6, 1, 0, 5, 4]
    assert tocarry[:len(pytest_tocarry)] == pytest.approx(pytest_tocarry)
    assert not ret_pass.str

def test_unit_cpuawkward_ListOffsetArray_argsort_strings_13():
    tocarry = []
    tocarry = (ctypes.c_int64*len(tocarry))(*tocarry)
    offsets = [0]
    offsets = (ctypes.c_int64*len(offsets))(*offsets)
    outlength = 0
    stringdata = [120, 120, 122, 122]
    stringdata = (ctypes.c_uint8*len(stringdata))(*stringdata)
    stringstarts = []
    stringstarts = (ctypes.c_int64*len(stringstarts))(*stringstarts)
    stringstops = []
    stringstops = (ctypes.c_int64*len(stringstops))(*stringstops)
    is_stable = True
    is_ascending = False
    is_local = True
    funcC = getattr(lib, 'awkward_ListOffsetArray_argsort_strings')
    ret_pass = funcC(tocarry, offsets, outlength, stringdata, stringstarts, stringstops, is_stable, is_ascending, is_local)
    pytest_tocarry = []
    assert tocarry[:len(pytest_tocarry)] == pytest.approx(pytest_tocarry)
    assert not ret_pass.str

def test_unit_cpuawkward_ListOffsetArray_argsort_strings_14():
    tocarry = [123, 123, 123, 123, 123, 123, 123]
    tocarry = (ctypes.c_int64*len(tocarry))(*tocarry)
    offsets = [0, 7]
    offsets = (ctypes.c_int64*len(offsets))(*offsets)
    outlength = 1
    stringdata = [120, 120, 97, 0, 99, 97, 0, 98, 97, 255, 128, 97, 122, 122]
    stringdata = (ctypes.c_uint8*len(stringdata))(*stringdata)
    stringstarts = [2, 5, 8, 9, 9, 10, 11]
    stringstarts = (ctypes.c_int64*len(stringstarts))(*stringstarts)
    stringstops = [5, 8, 9, 9, 10, 11, 12]
    stringstops = (ctypes.c_int64*len(stringstops))(*stringstops)
    is_stable = True
    is_ascending = False
    is_local = True
    funcC = getattr(lib, 'awkward_ListOffsetArray_argsort_strings')
    ret_pass = funcC(tocarry, offsets, outlength, stringdata, stringstarts, stringstops, is_stable, is_ascending, is_local)
    pytest_tocarry = [4, 5, 0, 1, 2, 6, 3]
    assert tocarry[:len(pytest_tocarry)] == pytest.approx(pytest_tocarry)
    assert not ret_pass.str

