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

def test_unit_cpuawkward_IndexedArray_unique_next_index_and_offsets_64_1():
    toindex = [123]
    toindex = (ctypes.c_int64*len(toindex))(*toindex)
    tooffsets = [123]
    tooffsets = (ctypes.c_int64*len(tooffsets))(*tooffsets)
    fromoffsets = [0]
    fromoffsets = (ctypes.c_int64*len(fromoffsets))(*fromoffsets)
    fromnulls = [0]
    fromnulls = (ctypes.c_int64*len(fromnulls))(*fromnulls)
    startslength = 0
    funcC = getattr(lib, 'awkward_IndexedArray_unique_next_index_and_offsets_64')
    ret_pass = funcC(toindex, tooffsets, fromoffsets, fromnulls, startslength)
    pytest_toindex = [0]
    assert toindex[:len(pytest_toindex)] == pytest.approx(pytest_toindex)
    pytest_tooffsets = [0]
    assert tooffsets[:len(pytest_tooffsets)] == pytest.approx(pytest_tooffsets)
    assert not ret_pass.str

def test_unit_cpuawkward_IndexedArray_unique_next_index_and_offsets_64_2():
    toindex = [123, 123, 123]
    toindex = (ctypes.c_int64*len(toindex))(*toindex)
    tooffsets = [123, 123, 123]
    tooffsets = (ctypes.c_int64*len(tooffsets))(*tooffsets)
    fromoffsets = [0, 0, 0]
    fromoffsets = (ctypes.c_int64*len(fromoffsets))(*fromoffsets)
    fromnulls = [1, 1, 0]
    fromnulls = (ctypes.c_int64*len(fromnulls))(*fromnulls)
    startslength = 2
    funcC = getattr(lib, 'awkward_IndexedArray_unique_next_index_and_offsets_64')
    ret_pass = funcC(toindex, tooffsets, fromoffsets, fromnulls, startslength)
    pytest_toindex = [-1, -1, 123]
    assert toindex[:len(pytest_toindex)] == pytest.approx(pytest_toindex)
    pytest_tooffsets = [0, 1, 2]
    assert tooffsets[:len(pytest_tooffsets)] == pytest.approx(pytest_tooffsets)
    assert not ret_pass.str

def test_unit_cpuawkward_IndexedArray_unique_next_index_and_offsets_64_3():
    toindex = [123, 123, 123, 123, 123, 123, 123]
    toindex = (ctypes.c_int64*len(toindex))(*toindex)
    tooffsets = [123, 123, 123, 123]
    tooffsets = (ctypes.c_int64*len(tooffsets))(*tooffsets)
    fromoffsets = [0, 2, 2, 3]
    fromoffsets = (ctypes.c_int64*len(fromoffsets))(*fromoffsets)
    fromnulls = [0, 0, 1, 0, 1, 0]
    fromnulls = (ctypes.c_int64*len(fromnulls))(*fromnulls)
    startslength = 3
    funcC = getattr(lib, 'awkward_IndexedArray_unique_next_index_and_offsets_64')
    ret_pass = funcC(toindex, tooffsets, fromoffsets, fromnulls, startslength)
    pytest_toindex = [0, 1, -1, 2, -1, 123, 123]
    assert toindex[:len(pytest_toindex)] == pytest.approx(pytest_toindex)
    pytest_tooffsets = [0, 3, 3, 5]
    assert tooffsets[:len(pytest_tooffsets)] == pytest.approx(pytest_tooffsets)
    assert not ret_pass.str

