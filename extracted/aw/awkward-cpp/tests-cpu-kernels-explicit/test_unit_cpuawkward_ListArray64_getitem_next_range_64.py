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

def test_unit_cpuawkward_ListArray64_getitem_next_range_64_1():
    tooffsets = [123, 123]
    tooffsets = (ctypes.c_int64*len(tooffsets))(*tooffsets)
    tocarry = []
    tocarry = (ctypes.c_int64*len(tocarry))(*tocarry)
    fromstarts = [5]
    fromstarts = (ctypes.c_int64*len(fromstarts))(*fromstarts)
    fromstops = [2]
    fromstops = (ctypes.c_int64*len(fromstops))(*fromstops)
    lenstarts = 1
    start = 9223372036854775807
    stop = 9223372036854775807
    step = 1
    funcC = getattr(lib, 'awkward_ListArray64_getitem_next_range_64')
    ret_pass = funcC(tooffsets, tocarry, fromstarts, fromstops, lenstarts, start, stop, step)
    pytest_tooffsets = [0, 0]
    assert tooffsets[:len(pytest_tooffsets)] == pytest.approx(pytest_tooffsets)
    pytest_tocarry = []
    assert tocarry[:len(pytest_tocarry)] == pytest.approx(pytest_tocarry)
    assert not ret_pass.str

def test_unit_cpuawkward_ListArray64_getitem_next_range_64_2():
    tooffsets = [123, 123]
    tooffsets = (ctypes.c_int64*len(tooffsets))(*tooffsets)
    tocarry = []
    tocarry = (ctypes.c_int64*len(tocarry))(*tocarry)
    fromstarts = [2147483647]
    fromstarts = (ctypes.c_int64*len(fromstarts))(*fromstarts)
    fromstops = [-2147483648]
    fromstops = (ctypes.c_int64*len(fromstops))(*fromstops)
    lenstarts = 1
    start = 9223372036854775807
    stop = 9223372036854775807
    step = 1
    funcC = getattr(lib, 'awkward_ListArray64_getitem_next_range_64')
    ret_pass = funcC(tooffsets, tocarry, fromstarts, fromstops, lenstarts, start, stop, step)
    pytest_tooffsets = [0, 0]
    assert tooffsets[:len(pytest_tooffsets)] == pytest.approx(pytest_tooffsets)
    pytest_tocarry = []
    assert tocarry[:len(pytest_tocarry)] == pytest.approx(pytest_tocarry)
    assert not ret_pass.str

def test_unit_cpuawkward_ListArray64_getitem_next_range_64_3():
    tooffsets = [123]
    tooffsets = (ctypes.c_int64*len(tooffsets))(*tooffsets)
    tocarry = []
    tocarry = (ctypes.c_int64*len(tocarry))(*tocarry)
    fromstarts = []
    fromstarts = (ctypes.c_int64*len(fromstarts))(*fromstarts)
    fromstops = []
    fromstops = (ctypes.c_int64*len(fromstops))(*fromstops)
    lenstarts = 0
    start = 0
    stop = 0
    step = 0
    funcC = getattr(lib, 'awkward_ListArray64_getitem_next_range_64')
    ret_pass = funcC(tooffsets, tocarry, fromstarts, fromstops, lenstarts, start, stop, step)
    pytest_tooffsets = [0]
    assert tooffsets[:len(pytest_tooffsets)] == pytest.approx(pytest_tooffsets)
    pytest_tocarry = []
    assert tocarry[:len(pytest_tocarry)] == pytest.approx(pytest_tocarry)
    assert not ret_pass.str

def test_unit_cpuawkward_ListArray64_getitem_next_range_64_4():
    tooffsets = [123, 123, 123, 123, 123, 123]
    tooffsets = (ctypes.c_int64*len(tooffsets))(*tooffsets)
    tocarry = [123, 123, 123, 123, 123, 123, 123]
    tocarry = (ctypes.c_int64*len(tocarry))(*tocarry)
    fromstarts = [0, 2, 2, 3, 5]
    fromstarts = (ctypes.c_int64*len(fromstarts))(*fromstarts)
    fromstops = [2, 2, 3, 5, 7]
    fromstops = (ctypes.c_int64*len(fromstops))(*fromstops)
    lenstarts = 5
    start = 0
    stop = 3
    step = 1
    funcC = getattr(lib, 'awkward_ListArray64_getitem_next_range_64')
    ret_pass = funcC(tooffsets, tocarry, fromstarts, fromstops, lenstarts, start, stop, step)
    pytest_tooffsets = [0, 2, 2, 3, 5, 7]
    assert tooffsets[:len(pytest_tooffsets)] == pytest.approx(pytest_tooffsets)
    pytest_tocarry = [0, 1, 2, 3, 4, 5, 6]
    assert tocarry[:len(pytest_tocarry)] == pytest.approx(pytest_tocarry)
    assert not ret_pass.str

def test_unit_cpuawkward_ListArray64_getitem_next_range_64_5():
    tooffsets = [123, 123, 123, 123, 123, 123]
    tooffsets = (ctypes.c_int64*len(tooffsets))(*tooffsets)
    tocarry = [123, 123, 123]
    tocarry = (ctypes.c_int64*len(tocarry))(*tocarry)
    fromstarts = [0, 2, 2, 3, 5]
    fromstarts = (ctypes.c_int64*len(fromstarts))(*fromstarts)
    fromstops = [2, 2, 3, 5, 7]
    fromstops = (ctypes.c_int64*len(fromstops))(*fromstops)
    lenstarts = 5
    start = 7
    stop = 0
    step = -1
    funcC = getattr(lib, 'awkward_ListArray64_getitem_next_range_64')
    ret_pass = funcC(tooffsets, tocarry, fromstarts, fromstops, lenstarts, start, stop, step)
    pytest_tooffsets = [0, 1, 1, 1, 2, 3]
    assert tooffsets[:len(pytest_tooffsets)] == pytest.approx(pytest_tooffsets)
    pytest_tocarry = [1, 4, 6]
    assert tocarry[:len(pytest_tocarry)] == pytest.approx(pytest_tocarry)
    assert not ret_pass.str

def test_unit_cpuawkward_ListArray64_getitem_next_range_64_6():
    tooffsets = [123, 123, 123, 123, 123, 123]
    tooffsets = (ctypes.c_int64*len(tooffsets))(*tooffsets)
    tocarry = []
    tocarry = (ctypes.c_int64*len(tocarry))(*tocarry)
    fromstarts = [0, 2, 2, 3, 5]
    fromstarts = (ctypes.c_int64*len(fromstarts))(*fromstarts)
    fromstops = [2, 2, 3, 5, 7]
    fromstops = (ctypes.c_int64*len(fromstops))(*fromstops)
    lenstarts = 5
    start = 0
    stop = 2
    step = 0
    funcC = getattr(lib, 'awkward_ListArray64_getitem_next_range_64')
    ret_pass = funcC(tooffsets, tocarry, fromstarts, fromstops, lenstarts, start, stop, step)
    pytest_tooffsets = [0, 0, 0, 0, 0, 0]
    assert tooffsets[:len(pytest_tooffsets)] == pytest.approx(pytest_tooffsets)
    pytest_tocarry = []
    assert tocarry[:len(pytest_tocarry)] == pytest.approx(pytest_tocarry)
    assert not ret_pass.str

def test_unit_cpuawkward_ListArray64_getitem_next_range_64_7():
    tooffsets = [123, 123, 123, 123, 123, 123, 123]
    tooffsets = (ctypes.c_int64*len(tooffsets))(*tooffsets)
    tocarry = [123, 123, 123, 123, 123, 123]
    tocarry = (ctypes.c_int64*len(tocarry))(*tocarry)
    fromstarts = [0, 3, 3, 5, 7, 9]
    fromstarts = (ctypes.c_int64*len(fromstarts))(*fromstarts)
    fromstops = [3, 3, 5, 7, 9, 11]
    fromstops = (ctypes.c_int64*len(fromstops))(*fromstops)
    lenstarts = 6
    start = 0
    stop = 6
    step = 2
    funcC = getattr(lib, 'awkward_ListArray64_getitem_next_range_64')
    ret_pass = funcC(tooffsets, tocarry, fromstarts, fromstops, lenstarts, start, stop, step)
    pytest_tooffsets = [0, 2, 2, 3, 4, 5, 6]
    assert tooffsets[:len(pytest_tooffsets)] == pytest.approx(pytest_tooffsets)
    pytest_tocarry = [0, 2, 3, 5, 7, 9]
    assert tocarry[:len(pytest_tocarry)] == pytest.approx(pytest_tocarry)
    assert not ret_pass.str

def test_unit_cpuawkward_ListArray64_getitem_next_range_64_8():
    tooffsets = [123, 123, 123, 123, 123, 123, 123]
    tooffsets = (ctypes.c_int64*len(tooffsets))(*tooffsets)
    tocarry = [123]
    tocarry = (ctypes.c_int64*len(tocarry))(*tocarry)
    fromstarts = [0, 3, 3, 5, 7, 9]
    fromstarts = (ctypes.c_int64*len(fromstarts))(*fromstarts)
    fromstops = [3, 3, 5, 7, 9, 11]
    fromstops = (ctypes.c_int64*len(fromstops))(*fromstops)
    lenstarts = 6
    start = 2
    stop = 6
    step = 2
    funcC = getattr(lib, 'awkward_ListArray64_getitem_next_range_64')
    ret_pass = funcC(tooffsets, tocarry, fromstarts, fromstops, lenstarts, start, stop, step)
    pytest_tooffsets = [0, 1, 1, 1, 1, 1, 1]
    assert tooffsets[:len(pytest_tooffsets)] == pytest.approx(pytest_tooffsets)
    pytest_tocarry = [2]
    assert tocarry[:len(pytest_tocarry)] == pytest.approx(pytest_tocarry)
    assert not ret_pass.str

def test_unit_cpuawkward_ListArray64_getitem_next_range_64_9():
    tooffsets = [123, 123, 123, 123, 123, 123, 123]
    tooffsets = (ctypes.c_int64*len(tooffsets))(*tooffsets)
    tocarry = []
    tocarry = (ctypes.c_int64*len(tocarry))(*tocarry)
    fromstarts = [0, 3, 3, 5, 7, 9]
    fromstarts = (ctypes.c_int64*len(fromstarts))(*fromstarts)
    fromstops = [3, 3, 5, 7, 9, 11]
    fromstops = (ctypes.c_int64*len(fromstops))(*fromstops)
    lenstarts = 6
    start = 6
    stop = 2
    step = -2
    funcC = getattr(lib, 'awkward_ListArray64_getitem_next_range_64')
    ret_pass = funcC(tooffsets, tocarry, fromstarts, fromstops, lenstarts, start, stop, step)
    pytest_tooffsets = [0, 0, 0, 0, 0, 0, 0]
    assert tooffsets[:len(pytest_tooffsets)] == pytest.approx(pytest_tooffsets)
    pytest_tocarry = []
    assert tocarry[:len(pytest_tocarry)] == pytest.approx(pytest_tocarry)
    assert not ret_pass.str

def test_unit_cpuawkward_ListArray64_getitem_next_range_64_10():
    tooffsets = [123, 123, 123, 123, 123, 123, 123]
    tooffsets = (ctypes.c_int64*len(tooffsets))(*tooffsets)
    tocarry = []
    tocarry = (ctypes.c_int64*len(tocarry))(*tocarry)
    fromstarts = [0, 3, 3, 5, 7, 9]
    fromstarts = (ctypes.c_int64*len(fromstarts))(*fromstarts)
    fromstops = [3, 3, 5, 7, 9, 11]
    fromstops = (ctypes.c_int64*len(fromstops))(*fromstops)
    lenstarts = 6
    start = 0
    stop = 6
    step = -2
    funcC = getattr(lib, 'awkward_ListArray64_getitem_next_range_64')
    ret_pass = funcC(tooffsets, tocarry, fromstarts, fromstops, lenstarts, start, stop, step)
    pytest_tooffsets = [0, 0, 0, 0, 0, 0, 0]
    assert tooffsets[:len(pytest_tooffsets)] == pytest.approx(pytest_tooffsets)
    pytest_tocarry = []
    assert tocarry[:len(pytest_tocarry)] == pytest.approx(pytest_tocarry)
    assert not ret_pass.str

def test_unit_cpuawkward_ListArray64_getitem_next_range_64_11():
    tooffsets = [123, 123, 123, 123, 123, 123]
    tooffsets = (ctypes.c_int64*len(tooffsets))(*tooffsets)
    tocarry = [123, 123, 123]
    tocarry = (ctypes.c_int64*len(tocarry))(*tocarry)
    fromstarts = [0, 2, 2, 3, 5]
    fromstarts = (ctypes.c_int64*len(fromstarts))(*fromstarts)
    fromstops = [2, 2, 3, 5, 7]
    fromstops = (ctypes.c_int64*len(fromstops))(*fromstops)
    lenstarts = 5
    start = 7
    stop = 0
    step = -2
    funcC = getattr(lib, 'awkward_ListArray64_getitem_next_range_64')
    ret_pass = funcC(tooffsets, tocarry, fromstarts, fromstops, lenstarts, start, stop, step)
    pytest_tooffsets = [0, 1, 1, 1, 2, 3]
    assert tooffsets[:len(pytest_tooffsets)] == pytest.approx(pytest_tooffsets)
    pytest_tocarry = [1, 4, 6]
    assert tocarry[:len(pytest_tocarry)] == pytest.approx(pytest_tocarry)
    assert not ret_pass.str

def test_unit_cpuawkward_ListArray64_getitem_next_range_64_12():
    tooffsets = [123, 123, 123]
    tooffsets = (ctypes.c_int64*len(tooffsets))(*tooffsets)
    tocarry = [123, 123, 123, 123, 123]
    tocarry = (ctypes.c_int64*len(tocarry))(*tocarry)
    fromstarts = [2, 0]
    fromstarts = (ctypes.c_int64*len(fromstarts))(*fromstarts)
    fromstops = [7, 0]
    fromstops = (ctypes.c_int64*len(fromstops))(*fromstops)
    lenstarts = 2
    start = 9223372036854775807
    stop = 9223372036854775807
    step = -9223372036854775808
    funcC = getattr(lib, 'awkward_ListArray64_getitem_next_range_64')
    ret_pass = funcC(tooffsets, tocarry, fromstarts, fromstops, lenstarts, start, stop, step)
    pytest_tooffsets = [0, 1, 1]
    assert tooffsets[:len(pytest_tooffsets)] == pytest.approx(pytest_tooffsets)
    pytest_tocarry = [6, 123, 123, 123, 123]
    assert tocarry[:len(pytest_tocarry)] == pytest.approx(pytest_tocarry)
    assert not ret_pass.str

def test_unit_cpuawkward_ListArray64_getitem_next_range_64_13():
    tooffsets = [123, 123, 123]
    tooffsets = (ctypes.c_int64*len(tooffsets))(*tooffsets)
    tocarry = [123, 123, 123, 123, 123]
    tocarry = (ctypes.c_int64*len(tocarry))(*tocarry)
    fromstarts = [2, 0]
    fromstarts = (ctypes.c_int64*len(fromstarts))(*fromstarts)
    fromstops = [7, 0]
    fromstops = (ctypes.c_int64*len(fromstops))(*fromstops)
    lenstarts = 2
    start = 9223372036854775807
    stop = 9223372036854775807
    step = 9223372036854775807
    funcC = getattr(lib, 'awkward_ListArray64_getitem_next_range_64')
    ret_pass = funcC(tooffsets, tocarry, fromstarts, fromstops, lenstarts, start, stop, step)
    pytest_tooffsets = [0, 1, 1]
    assert tooffsets[:len(pytest_tooffsets)] == pytest.approx(pytest_tooffsets)
    pytest_tocarry = [2, 123, 123, 123, 123]
    assert tocarry[:len(pytest_tocarry)] == pytest.approx(pytest_tocarry)
    assert not ret_pass.str

def test_unit_cpuawkward_ListArray64_getitem_next_range_64_14():
    tooffsets = [123, 123, 123]
    tooffsets = (ctypes.c_int64*len(tooffsets))(*tooffsets)
    tocarry = [123, 123, 123, 123, 123]
    tocarry = (ctypes.c_int64*len(tocarry))(*tocarry)
    fromstarts = [2, 0]
    fromstarts = (ctypes.c_int64*len(fromstarts))(*fromstarts)
    fromstops = [7, 0]
    fromstops = (ctypes.c_int64*len(fromstops))(*fromstops)
    lenstarts = 2
    start = 9223372036854775807
    stop = 9223372036854775807
    step = -2
    funcC = getattr(lib, 'awkward_ListArray64_getitem_next_range_64')
    ret_pass = funcC(tooffsets, tocarry, fromstarts, fromstops, lenstarts, start, stop, step)
    pytest_tooffsets = [0, 3, 3]
    assert tooffsets[:len(pytest_tooffsets)] == pytest.approx(pytest_tooffsets)
    pytest_tocarry = [6, 4, 2, 123, 123]
    assert tocarry[:len(pytest_tocarry)] == pytest.approx(pytest_tocarry)
    assert not ret_pass.str

def test_unit_cpuawkward_ListArray64_getitem_next_range_64_15():
    tooffsets = [123, 123, 123]
    tooffsets = (ctypes.c_int64*len(tooffsets))(*tooffsets)
    tocarry = [123, 123, 123, 123, 123]
    tocarry = (ctypes.c_int64*len(tocarry))(*tocarry)
    fromstarts = [2, 0]
    fromstarts = (ctypes.c_int64*len(fromstarts))(*fromstarts)
    fromstops = [7, 0]
    fromstops = (ctypes.c_int64*len(fromstops))(*fromstops)
    lenstarts = 2
    start = 9223372036854775807
    stop = 9223372036854775807
    step = 3
    funcC = getattr(lib, 'awkward_ListArray64_getitem_next_range_64')
    ret_pass = funcC(tooffsets, tocarry, fromstarts, fromstops, lenstarts, start, stop, step)
    pytest_tooffsets = [0, 2, 2]
    assert tooffsets[:len(pytest_tooffsets)] == pytest.approx(pytest_tooffsets)
    pytest_tocarry = [2, 5, 123, 123, 123]
    assert tocarry[:len(pytest_tocarry)] == pytest.approx(pytest_tocarry)
    assert not ret_pass.str

def test_unit_cpuawkward_ListArray64_getitem_next_range_64_16():
    tooffsets = [123, 123]
    tooffsets = (ctypes.c_int64*len(tooffsets))(*tooffsets)
    tocarry = [123, 123, 123, 123, 123]
    tocarry = (ctypes.c_int64*len(tocarry))(*tocarry)
    fromstarts = [0]
    fromstarts = (ctypes.c_int64*len(fromstarts))(*fromstarts)
    fromstops = [5]
    fromstops = (ctypes.c_int64*len(fromstops))(*fromstops)
    lenstarts = 1
    start = -4
    stop = -1
    step = 1
    funcC = getattr(lib, 'awkward_ListArray64_getitem_next_range_64')
    ret_pass = funcC(tooffsets, tocarry, fromstarts, fromstops, lenstarts, start, stop, step)
    pytest_tooffsets = [0, 3]
    assert tooffsets[:len(pytest_tooffsets)] == pytest.approx(pytest_tooffsets)
    pytest_tocarry = [1, 2, 3, 123, 123]
    assert tocarry[:len(pytest_tocarry)] == pytest.approx(pytest_tocarry)
    assert not ret_pass.str

def test_unit_cpuawkward_ListArray64_getitem_next_range_64_17():
    tooffsets = [123, 123]
    tooffsets = (ctypes.c_int64*len(tooffsets))(*tooffsets)
    tocarry = [123, 123, 123, 123, 123]
    tocarry = (ctypes.c_int64*len(tocarry))(*tocarry)
    fromstarts = [0]
    fromstarts = (ctypes.c_int64*len(fromstarts))(*fromstarts)
    fromstops = [5]
    fromstops = (ctypes.c_int64*len(fromstops))(*fromstops)
    lenstarts = 1
    start = -1
    stop = -6
    step = -1
    funcC = getattr(lib, 'awkward_ListArray64_getitem_next_range_64')
    ret_pass = funcC(tooffsets, tocarry, fromstarts, fromstops, lenstarts, start, stop, step)
    pytest_tooffsets = [0, 5]
    assert tooffsets[:len(pytest_tooffsets)] == pytest.approx(pytest_tooffsets)
    pytest_tocarry = [4, 3, 2, 1, 0]
    assert tocarry[:len(pytest_tocarry)] == pytest.approx(pytest_tocarry)
    assert not ret_pass.str

