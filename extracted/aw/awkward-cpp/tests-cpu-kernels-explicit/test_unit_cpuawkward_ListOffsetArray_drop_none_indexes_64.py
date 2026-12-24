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

def test_unit_cpuawkward_ListOffsetArray_drop_none_indexes_64_1():
    tooffsets = []
    tooffsets = (ctypes.c_int64*len(tooffsets))(*tooffsets)
    noneindexes = []
    noneindexes = (ctypes.c_int64*len(noneindexes))(*noneindexes)
    length_indexes = 0
    fromoffsets = []
    fromoffsets = (ctypes.c_int64*len(fromoffsets))(*fromoffsets)
    length_offsets = 0
    funcC = getattr(lib, 'awkward_ListOffsetArray_drop_none_indexes_64')
    ret_pass = funcC(tooffsets, noneindexes, fromoffsets, length_offsets, length_indexes)
    pytest_tooffsets = []
    assert tooffsets[:len(pytest_tooffsets)] == pytest.approx(pytest_tooffsets)
    assert not ret_pass.str

def test_unit_cpuawkward_ListOffsetArray_drop_none_indexes_64_2():
    tooffsets = []
    tooffsets = (ctypes.c_int64*len(tooffsets))(*tooffsets)
    noneindexes = [0]
    noneindexes = (ctypes.c_int64*len(noneindexes))(*noneindexes)
    length_indexes = 1
    fromoffsets = []
    fromoffsets = (ctypes.c_int64*len(fromoffsets))(*fromoffsets)
    length_offsets = 0
    funcC = getattr(lib, 'awkward_ListOffsetArray_drop_none_indexes_64')
    ret_pass = funcC(tooffsets, noneindexes, fromoffsets, length_offsets, length_indexes)
    pytest_tooffsets = []
    assert tooffsets[:len(pytest_tooffsets)] == pytest.approx(pytest_tooffsets)
    assert not ret_pass.str

def test_unit_cpuawkward_ListOffsetArray_drop_none_indexes_64_3():
    tooffsets = [123]
    tooffsets = (ctypes.c_int64*len(tooffsets))(*tooffsets)
    noneindexes = []
    noneindexes = (ctypes.c_int64*len(noneindexes))(*noneindexes)
    length_indexes = 0
    fromoffsets = [0]
    fromoffsets = (ctypes.c_int64*len(fromoffsets))(*fromoffsets)
    length_offsets = 1
    funcC = getattr(lib, 'awkward_ListOffsetArray_drop_none_indexes_64')
    ret_pass = funcC(tooffsets, noneindexes, fromoffsets, length_offsets, length_indexes)
    pytest_tooffsets = [0]
    assert tooffsets[:len(pytest_tooffsets)] == pytest.approx(pytest_tooffsets)
    assert not ret_pass.str

def test_unit_cpuawkward_ListOffsetArray_drop_none_indexes_64_4():
    tooffsets = [123, 123, 123, 123, 123]
    tooffsets = (ctypes.c_int64*len(tooffsets))(*tooffsets)
    noneindexes = [-1, -1, -1, -1, -1, -1, -1]
    noneindexes = (ctypes.c_int64*len(noneindexes))(*noneindexes)
    length_indexes = 7
    fromoffsets = [0, 2, 3, 5, 7]
    fromoffsets = (ctypes.c_int64*len(fromoffsets))(*fromoffsets)
    length_offsets = 5
    funcC = getattr(lib, 'awkward_ListOffsetArray_drop_none_indexes_64')
    ret_pass = funcC(tooffsets, noneindexes, fromoffsets, length_offsets, length_indexes)
    pytest_tooffsets = [0, 0, 0, 0, 0]
    assert tooffsets[:len(pytest_tooffsets)] == pytest.approx(pytest_tooffsets)
    assert not ret_pass.str

def test_unit_cpuawkward_ListOffsetArray_drop_none_indexes_64_5():
    tooffsets = [123, 123, 123, 123, 123]
    tooffsets = (ctypes.c_int64*len(tooffsets))(*tooffsets)
    noneindexes = [-1, 0, -1, 0, 0, -1, 0]
    noneindexes = (ctypes.c_int64*len(noneindexes))(*noneindexes)
    length_indexes = 7
    fromoffsets = [0, 2, 3, 5, 7]
    fromoffsets = (ctypes.c_int64*len(fromoffsets))(*fromoffsets)
    length_offsets = 5
    funcC = getattr(lib, 'awkward_ListOffsetArray_drop_none_indexes_64')
    ret_pass = funcC(tooffsets, noneindexes, fromoffsets, length_offsets, length_indexes)
    pytest_tooffsets = [0, 1, 1, 3, 4]
    assert tooffsets[:len(pytest_tooffsets)] == pytest.approx(pytest_tooffsets)
    assert not ret_pass.str

def test_unit_cpuawkward_ListOffsetArray_drop_none_indexes_64_6():
    tooffsets = [123, 123, 123, 123, 123]
    tooffsets = (ctypes.c_int64*len(tooffsets))(*tooffsets)
    noneindexes = [0, 0, 0, 0, 0, 0]
    noneindexes = (ctypes.c_int64*len(noneindexes))(*noneindexes)
    length_indexes = 6
    fromoffsets = [0, 2, 3, 5, 6]
    fromoffsets = (ctypes.c_int64*len(fromoffsets))(*fromoffsets)
    length_offsets = 5
    funcC = getattr(lib, 'awkward_ListOffsetArray_drop_none_indexes_64')
    ret_pass = funcC(tooffsets, noneindexes, fromoffsets, length_offsets, length_indexes)
    pytest_tooffsets = [0, 2, 3, 5, 6]
    assert tooffsets[:len(pytest_tooffsets)] == pytest.approx(pytest_tooffsets)
    assert not ret_pass.str

def test_unit_cpuawkward_ListOffsetArray_drop_none_indexes_64_7():
    tooffsets = [123, 123, 123, 123, 123]
    tooffsets = (ctypes.c_int64*len(tooffsets))(*tooffsets)
    noneindexes = [0, 0, 0, 0, 0, 0]
    noneindexes = (ctypes.c_int64*len(noneindexes))(*noneindexes)
    length_indexes = 6
    fromoffsets = [0, 0, 0, 0, 0]
    fromoffsets = (ctypes.c_int64*len(fromoffsets))(*fromoffsets)
    length_offsets = 5
    funcC = getattr(lib, 'awkward_ListOffsetArray_drop_none_indexes_64')
    ret_pass = funcC(tooffsets, noneindexes, fromoffsets, length_offsets, length_indexes)
    pytest_tooffsets = [0, 0, 0, 0, 0]
    assert tooffsets[:len(pytest_tooffsets)] == pytest.approx(pytest_tooffsets)
    assert not ret_pass.str

def test_unit_cpuawkward_ListOffsetArray_drop_none_indexes_64_8():
    tooffsets = [123, 123, 123, 123, 123]
    tooffsets = (ctypes.c_int64*len(tooffsets))(*tooffsets)
    noneindexes = [0, 0, 0, 0, 0, 0]
    noneindexes = (ctypes.c_int64*len(noneindexes))(*noneindexes)
    length_indexes = 6
    fromoffsets = [0, 2, 3, 3, 6]
    fromoffsets = (ctypes.c_int64*len(fromoffsets))(*fromoffsets)
    length_offsets = 5
    funcC = getattr(lib, 'awkward_ListOffsetArray_drop_none_indexes_64')
    ret_pass = funcC(tooffsets, noneindexes, fromoffsets, length_offsets, length_indexes)
    pytest_tooffsets = [0, 2, 3, 3, 6]
    assert tooffsets[:len(pytest_tooffsets)] == pytest.approx(pytest_tooffsets)
    assert not ret_pass.str

def test_unit_cpuawkward_ListOffsetArray_drop_none_indexes_64_9():
    tooffsets = [123, 123, 123, 123, 123]
    tooffsets = (ctypes.c_int64*len(tooffsets))(*tooffsets)
    noneindexes = [-1, -1, -1, -1, -1, -1]
    noneindexes = (ctypes.c_int64*len(noneindexes))(*noneindexes)
    length_indexes = 6
    fromoffsets = [0, 2, 3, 3, 6]
    fromoffsets = (ctypes.c_int64*len(fromoffsets))(*fromoffsets)
    length_offsets = 5
    funcC = getattr(lib, 'awkward_ListOffsetArray_drop_none_indexes_64')
    ret_pass = funcC(tooffsets, noneindexes, fromoffsets, length_offsets, length_indexes)
    pytest_tooffsets = [0, 0, 0, 0, 0]
    assert tooffsets[:len(pytest_tooffsets)] == pytest.approx(pytest_tooffsets)
    assert not ret_pass.str

def test_unit_cpuawkward_ListOffsetArray_drop_none_indexes_64_10():
    tooffsets = [123, 123]
    tooffsets = (ctypes.c_int64*len(tooffsets))(*tooffsets)
    fromoffsets = [0, 4]
    fromoffsets = (ctypes.c_int64*len(fromoffsets))(*fromoffsets)
    noneindexes = [-1, 0]
    noneindexes = (ctypes.c_int64*len(noneindexes))(*noneindexes)
    length_offsets = 2
    length_indexes = 2
    funcC = getattr(lib, 'awkward_ListOffsetArray_drop_none_indexes_64')
    assert funcC(tooffsets, noneindexes, fromoffsets, length_offsets, length_indexes).str.decode('utf-8') == "offsets[i] > len(content)"

def test_unit_cpuawkward_ListOffsetArray_drop_none_indexes_64_11():
    tooffsets = [123, 123, 123]
    tooffsets = (ctypes.c_int64*len(tooffsets))(*tooffsets)
    fromoffsets = [1, 3, 5]
    fromoffsets = (ctypes.c_int64*len(fromoffsets))(*fromoffsets)
    noneindexes = [-1, 0, -1, 2, -1]
    noneindexes = (ctypes.c_int64*len(noneindexes))(*noneindexes)
    length_offsets = 3
    length_indexes = 5
    funcC = getattr(lib, 'awkward_ListOffsetArray_drop_none_indexes_64')
    ret_pass = funcC(tooffsets, noneindexes, fromoffsets, length_offsets, length_indexes)
    pytest_tooffsets = [0, 1, 2]
    assert tooffsets[:len(pytest_tooffsets)] == pytest.approx(pytest_tooffsets)
    assert not ret_pass.str

def test_unit_cpuawkward_ListOffsetArray_drop_none_indexes_64_12():
    tooffsets = [123, 123, 123, 123]
    tooffsets = (ctypes.c_int64*len(tooffsets))(*tooffsets)
    fromoffsets = [0, 2, 2, 5]
    fromoffsets = (ctypes.c_int64*len(fromoffsets))(*fromoffsets)
    noneindexes = [-1, 0, -1, 2, -1]
    noneindexes = (ctypes.c_int64*len(noneindexes))(*noneindexes)
    length_offsets = 4
    length_indexes = 5
    funcC = getattr(lib, 'awkward_ListOffsetArray_drop_none_indexes_64')
    ret_pass = funcC(tooffsets, noneindexes, fromoffsets, length_offsets, length_indexes)
    pytest_tooffsets = [0, 1, 1, 2]
    assert tooffsets[:len(pytest_tooffsets)] == pytest.approx(pytest_tooffsets)
    assert not ret_pass.str

def test_unit_cpuawkward_ListOffsetArray_drop_none_indexes_64_13():
    tooffsets = [123, 123, 123]
    tooffsets = (ctypes.c_int64*len(tooffsets))(*tooffsets)
    fromoffsets = [2, 1, 3]
    fromoffsets = (ctypes.c_int64*len(fromoffsets))(*fromoffsets)
    noneindexes = [-1, 0, -1]
    noneindexes = (ctypes.c_int64*len(noneindexes))(*noneindexes)
    length_offsets = 3
    length_indexes = 3
    funcC = getattr(lib, 'awkward_ListOffsetArray_drop_none_indexes_64')
    ret_pass = funcC(tooffsets, noneindexes, fromoffsets, length_offsets, length_indexes)
    pytest_tooffsets = [1, 0, 1]
    assert tooffsets[:len(pytest_tooffsets)] == pytest.approx(pytest_tooffsets)
    assert not ret_pass.str

def test_unit_cpuawkward_ListOffsetArray_drop_none_indexes_64_14():
    tooffsets = [123]
    tooffsets = (ctypes.c_int64*len(tooffsets))(*tooffsets)
    fromoffsets = [0]
    fromoffsets = (ctypes.c_int64*len(fromoffsets))(*fromoffsets)
    noneindexes = []
    noneindexes = (ctypes.c_int64*len(noneindexes))(*noneindexes)
    length_offsets = 1
    length_indexes = 0
    funcC = getattr(lib, 'awkward_ListOffsetArray_drop_none_indexes_64')
    ret_pass = funcC(tooffsets, noneindexes, fromoffsets, length_offsets, length_indexes)
    pytest_tooffsets = [0]
    assert tooffsets[:len(pytest_tooffsets)] == pytest.approx(pytest_tooffsets)
    assert not ret_pass.str

def test_unit_cpuawkward_ListOffsetArray_drop_none_indexes_64_15():
    tooffsets = [123]
    tooffsets = (ctypes.c_int64*len(tooffsets))(*tooffsets)
    fromoffsets = [3]
    fromoffsets = (ctypes.c_int64*len(fromoffsets))(*fromoffsets)
    noneindexes = [0, -1, 1]
    noneindexes = (ctypes.c_int64*len(noneindexes))(*noneindexes)
    length_offsets = 1
    length_indexes = 3
    funcC = getattr(lib, 'awkward_ListOffsetArray_drop_none_indexes_64')
    ret_pass = funcC(tooffsets, noneindexes, fromoffsets, length_offsets, length_indexes)
    pytest_tooffsets = [2]
    assert tooffsets[:len(pytest_tooffsets)] == pytest.approx(pytest_tooffsets)
    assert not ret_pass.str

