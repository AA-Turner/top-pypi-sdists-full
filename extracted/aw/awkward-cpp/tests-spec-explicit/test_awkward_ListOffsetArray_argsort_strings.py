import pytest
import numpy
import kernels

def test_awkward_ListOffsetArray_argsort_strings_1():
	tocarry = [123, 123, 123, 123, 123, 123]
	offsets = [0, 3, 3, 6]
	outlength = 3
	stringdata = [97, 0, 99, 97, 0, 98, 97, 0, 0, 122, 0, 97]
	stringstarts = [0, 3, 6, 8, 8, 10]
	stringstops = [3, 6, 8, 8, 10, 12]
	is_stable = True
	is_ascending = True
	is_local = True
	funcPy = getattr(kernels, 'awkward_ListOffsetArray_argsort_strings')
	funcPy(tocarry = tocarry,offsets = offsets,outlength = outlength,stringdata = stringdata,stringstarts = stringstarts,stringstops = stringstops,is_stable = is_stable,is_ascending = is_ascending,is_local = is_local)
	pytest_tocarry = [2, 1, 0, 0, 2, 1]
	assert tocarry == pytest_tocarry


def test_awkward_ListOffsetArray_argsort_strings_2():
	tocarry = [123, 123, 123, 123, 123, 123]
	offsets = [0, 3, 3, 6]
	outlength = 3
	stringdata = [97, 0, 99, 97, 0, 98, 97, 0, 0, 122, 0, 97]
	stringstarts = [0, 3, 6, 8, 8, 10]
	stringstops = [3, 6, 8, 8, 10, 12]
	is_stable = False
	is_ascending = True
	is_local = True
	funcPy = getattr(kernels, 'awkward_ListOffsetArray_argsort_strings')
	funcPy(tocarry = tocarry,offsets = offsets,outlength = outlength,stringdata = stringdata,stringstarts = stringstarts,stringstops = stringstops,is_stable = is_stable,is_ascending = is_ascending,is_local = is_local)
	pytest_tocarry = [2, 1, 0, 0, 2, 1]
	assert tocarry == pytest_tocarry


def test_awkward_ListOffsetArray_argsort_strings_3():
	tocarry = [123, 123, 123, 123, 123, 123]
	offsets = [0, 3, 3, 6]
	outlength = 3
	stringdata = [97, 0, 99, 97, 0, 98, 97, 0, 0, 122, 0, 97]
	stringstarts = [0, 3, 6, 8, 8, 10]
	stringstops = [3, 6, 8, 8, 10, 12]
	is_stable = True
	is_ascending = True
	is_local = False
	funcPy = getattr(kernels, 'awkward_ListOffsetArray_argsort_strings')
	funcPy(tocarry = tocarry,offsets = offsets,outlength = outlength,stringdata = stringdata,stringstarts = stringstarts,stringstops = stringstops,is_stable = is_stable,is_ascending = is_ascending,is_local = is_local)
	pytest_tocarry = [2, 1, 0, 3, 5, 4]
	assert tocarry == pytest_tocarry


def test_awkward_ListOffsetArray_argsort_strings_4():
	tocarry = [123, 123, 123, 123, 123, 123]
	offsets = [0, 3, 3, 6]
	outlength = 3
	stringdata = [97, 0, 99, 97, 0, 98, 97, 0, 0, 122, 0, 97]
	stringstarts = [0, 3, 6, 8, 8, 10]
	stringstops = [3, 6, 8, 8, 10, 12]
	is_stable = False
	is_ascending = True
	is_local = False
	funcPy = getattr(kernels, 'awkward_ListOffsetArray_argsort_strings')
	funcPy(tocarry = tocarry,offsets = offsets,outlength = outlength,stringdata = stringdata,stringstarts = stringstarts,stringstops = stringstops,is_stable = is_stable,is_ascending = is_ascending,is_local = is_local)
	pytest_tocarry = [2, 1, 0, 3, 5, 4]
	assert tocarry == pytest_tocarry


def test_awkward_ListOffsetArray_argsort_strings_5():
	tocarry = [123, 123, 123, 123, 123, 123]
	offsets = [0, 3, 3, 6]
	outlength = 3
	stringdata = [97, 0, 99, 97, 0, 98, 97, 0, 0, 122, 0, 97]
	stringstarts = [0, 3, 6, 8, 8, 10]
	stringstops = [3, 6, 8, 8, 10, 12]
	is_stable = True
	is_ascending = False
	is_local = True
	funcPy = getattr(kernels, 'awkward_ListOffsetArray_argsort_strings')
	funcPy(tocarry = tocarry,offsets = offsets,outlength = outlength,stringdata = stringdata,stringstarts = stringstarts,stringstops = stringstops,is_stable = is_stable,is_ascending = is_ascending,is_local = is_local)
	pytest_tocarry = [0, 1, 2, 1, 2, 0]
	assert tocarry == pytest_tocarry


def test_awkward_ListOffsetArray_argsort_strings_6():
	tocarry = [123, 123, 123, 123, 123, 123]
	offsets = [0, 3, 3, 6]
	outlength = 3
	stringdata = [97, 0, 99, 97, 0, 98, 97, 0, 0, 122, 0, 97]
	stringstarts = [0, 3, 6, 8, 8, 10]
	stringstops = [3, 6, 8, 8, 10, 12]
	is_stable = False
	is_ascending = False
	is_local = True
	funcPy = getattr(kernels, 'awkward_ListOffsetArray_argsort_strings')
	funcPy(tocarry = tocarry,offsets = offsets,outlength = outlength,stringdata = stringdata,stringstarts = stringstarts,stringstops = stringstops,is_stable = is_stable,is_ascending = is_ascending,is_local = is_local)
	pytest_tocarry = [0, 1, 2, 1, 2, 0]
	assert tocarry == pytest_tocarry


def test_awkward_ListOffsetArray_argsort_strings_7():
	tocarry = [123, 123, 123, 123, 123, 123]
	offsets = [0, 3, 3, 6]
	outlength = 3
	stringdata = [97, 0, 99, 97, 0, 98, 97, 0, 0, 122, 0, 97]
	stringstarts = [0, 3, 6, 8, 8, 10]
	stringstops = [3, 6, 8, 8, 10, 12]
	is_stable = True
	is_ascending = False
	is_local = False
	funcPy = getattr(kernels, 'awkward_ListOffsetArray_argsort_strings')
	funcPy(tocarry = tocarry,offsets = offsets,outlength = outlength,stringdata = stringdata,stringstarts = stringstarts,stringstops = stringstops,is_stable = is_stable,is_ascending = is_ascending,is_local = is_local)
	pytest_tocarry = [0, 1, 2, 4, 5, 3]
	assert tocarry == pytest_tocarry


def test_awkward_ListOffsetArray_argsort_strings_8():
	tocarry = [123, 123, 123, 123, 123, 123]
	offsets = [0, 3, 3, 6]
	outlength = 3
	stringdata = [97, 0, 99, 97, 0, 98, 97, 0, 0, 122, 0, 97]
	stringstarts = [0, 3, 6, 8, 8, 10]
	stringstops = [3, 6, 8, 8, 10, 12]
	is_stable = False
	is_ascending = False
	is_local = False
	funcPy = getattr(kernels, 'awkward_ListOffsetArray_argsort_strings')
	funcPy(tocarry = tocarry,offsets = offsets,outlength = outlength,stringdata = stringdata,stringstarts = stringstarts,stringstops = stringstops,is_stable = is_stable,is_ascending = is_ascending,is_local = is_local)
	pytest_tocarry = [0, 1, 2, 4, 5, 3]
	assert tocarry == pytest_tocarry


def test_awkward_ListOffsetArray_argsort_strings_9():
	tocarry = []
	offsets = [0]
	outlength = 0
	stringdata = []
	stringstarts = []
	stringstops = []
	is_stable = True
	is_ascending = True
	is_local = True
	funcPy = getattr(kernels, 'awkward_ListOffsetArray_argsort_strings')
	funcPy(tocarry = tocarry,offsets = offsets,outlength = outlength,stringdata = stringdata,stringstarts = stringstarts,stringstops = stringstops,is_stable = is_stable,is_ascending = is_ascending,is_local = is_local)
	pytest_tocarry = []
	assert tocarry == pytest_tocarry


def test_awkward_ListOffsetArray_argsort_strings_10():
	tocarry = []
	offsets = [0, 0, 0, 0]
	outlength = 3
	stringdata = []
	stringstarts = []
	stringstops = []
	is_stable = True
	is_ascending = True
	is_local = True
	funcPy = getattr(kernels, 'awkward_ListOffsetArray_argsort_strings')
	funcPy(tocarry = tocarry,offsets = offsets,outlength = outlength,stringdata = stringdata,stringstarts = stringstarts,stringstops = stringstops,is_stable = is_stable,is_ascending = is_ascending,is_local = is_local)
	pytest_tocarry = []
	assert tocarry == pytest_tocarry


def test_awkward_ListOffsetArray_argsort_strings_11():
	tocarry = []
	offsets = [0]
	outlength = 0
	stringdata = [120, 120, 122, 122]
	stringstarts = []
	stringstops = []
	is_stable = True
	is_ascending = True
	is_local = True
	funcPy = getattr(kernels, 'awkward_ListOffsetArray_argsort_strings')
	funcPy(tocarry = tocarry,offsets = offsets,outlength = outlength,stringdata = stringdata,stringstarts = stringstarts,stringstops = stringstops,is_stable = is_stable,is_ascending = is_ascending,is_local = is_local)
	pytest_tocarry = []
	assert tocarry == pytest_tocarry


def test_awkward_ListOffsetArray_argsort_strings_12():
	tocarry = [123, 123, 123, 123, 123, 123, 123]
	offsets = [0, 7]
	outlength = 1
	stringdata = [120, 120, 97, 0, 99, 97, 0, 98, 97, 255, 128, 97, 122, 122]
	stringstarts = [2, 5, 8, 9, 9, 10, 11]
	stringstops = [5, 8, 9, 9, 10, 11, 12]
	is_stable = True
	is_ascending = True
	is_local = True
	funcPy = getattr(kernels, 'awkward_ListOffsetArray_argsort_strings')
	funcPy(tocarry = tocarry,offsets = offsets,outlength = outlength,stringdata = stringdata,stringstarts = stringstarts,stringstops = stringstops,is_stable = is_stable,is_ascending = is_ascending,is_local = is_local)
	pytest_tocarry = [3, 2, 6, 1, 0, 5, 4]
	assert tocarry == pytest_tocarry


def test_awkward_ListOffsetArray_argsort_strings_13():
	tocarry = []
	offsets = [0]
	outlength = 0
	stringdata = [120, 120, 122, 122]
	stringstarts = []
	stringstops = []
	is_stable = True
	is_ascending = False
	is_local = True
	funcPy = getattr(kernels, 'awkward_ListOffsetArray_argsort_strings')
	funcPy(tocarry = tocarry,offsets = offsets,outlength = outlength,stringdata = stringdata,stringstarts = stringstarts,stringstops = stringstops,is_stable = is_stable,is_ascending = is_ascending,is_local = is_local)
	pytest_tocarry = []
	assert tocarry == pytest_tocarry


def test_awkward_ListOffsetArray_argsort_strings_14():
	tocarry = [123, 123, 123, 123, 123, 123, 123]
	offsets = [0, 7]
	outlength = 1
	stringdata = [120, 120, 97, 0, 99, 97, 0, 98, 97, 255, 128, 97, 122, 122]
	stringstarts = [2, 5, 8, 9, 9, 10, 11]
	stringstops = [5, 8, 9, 9, 10, 11, 12]
	is_stable = True
	is_ascending = False
	is_local = True
	funcPy = getattr(kernels, 'awkward_ListOffsetArray_argsort_strings')
	funcPy(tocarry = tocarry,offsets = offsets,outlength = outlength,stringdata = stringdata,stringstarts = stringstarts,stringstops = stringstops,is_stable = is_stable,is_ascending = is_ascending,is_local = is_local)
	pytest_tocarry = [4, 5, 0, 1, 2, 6, 3]
	assert tocarry == pytest_tocarry


