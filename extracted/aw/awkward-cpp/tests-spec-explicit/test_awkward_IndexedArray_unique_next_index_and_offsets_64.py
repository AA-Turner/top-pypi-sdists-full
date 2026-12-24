import pytest
import numpy
import kernels

def test_awkward_IndexedArray_unique_next_index_and_offsets_64_1():
	toindex = [123]
	tooffsets = [123]
	fromoffsets = [0]
	fromnulls = [0]
	startslength = 0
	funcPy = getattr(kernels, 'awkward_IndexedArray_unique_next_index_and_offsets_64')
	funcPy(toindex = toindex,tooffsets = tooffsets,fromoffsets = fromoffsets,fromnulls = fromnulls,startslength = startslength)
	pytest_toindex = [0]
	pytest_tooffsets = [0]
	assert toindex == pytest_toindex
	assert tooffsets == pytest_tooffsets


def test_awkward_IndexedArray_unique_next_index_and_offsets_64_2():
	toindex = [123, 123, 123]
	tooffsets = [123, 123, 123]
	fromoffsets = [0, 0, 0]
	fromnulls = [1, 1, 0]
	startslength = 2
	funcPy = getattr(kernels, 'awkward_IndexedArray_unique_next_index_and_offsets_64')
	funcPy(toindex = toindex,tooffsets = tooffsets,fromoffsets = fromoffsets,fromnulls = fromnulls,startslength = startslength)
	pytest_toindex = [-1, -1, 123]
	pytest_tooffsets = [0, 1, 2]
	assert toindex == pytest_toindex
	assert tooffsets == pytest_tooffsets


def test_awkward_IndexedArray_unique_next_index_and_offsets_64_3():
	toindex = [123, 123, 123, 123, 123, 123, 123]
	tooffsets = [123, 123, 123, 123]
	fromoffsets = [0, 2, 2, 3]
	fromnulls = [0, 0, 1, 0, 1, 0]
	startslength = 3
	funcPy = getattr(kernels, 'awkward_IndexedArray_unique_next_index_and_offsets_64')
	funcPy(toindex = toindex,tooffsets = tooffsets,fromoffsets = fromoffsets,fromnulls = fromnulls,startslength = startslength)
	pytest_toindex = [0, 1, -1, 2, -1, 123, 123]
	pytest_tooffsets = [0, 3, 3, 5]
	assert toindex == pytest_toindex
	assert tooffsets == pytest_tooffsets


