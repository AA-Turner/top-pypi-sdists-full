import pytest
import numpy
import kernels

def test_awkward_NumpyArray_unique_strings_1():
	toptr = []
	outoffsets = [123]
	tolength = [123]
	toptr = []
	offsets = [0]
	offsetslength = 1
	funcPy = getattr(kernels, 'awkward_NumpyArray_unique_strings')
	funcPy(toptr = toptr,outoffsets = outoffsets,tolength = tolength,offsets = offsets,offsetslength = offsetslength)
	pytest_toptr = []
	pytest_outoffsets = [0]
	pytest_tolength = [1]
	assert toptr == pytest_toptr
	assert outoffsets == pytest_outoffsets
	assert tolength == pytest_tolength


def test_awkward_NumpyArray_unique_strings_2():
	toptr = []
	outoffsets = [123, 123, 123, 123]
	tolength = [123]
	toptr = []
	offsets = [0, 0, 0, 0]
	offsetslength = 4
	funcPy = getattr(kernels, 'awkward_NumpyArray_unique_strings')
	funcPy(toptr = toptr,outoffsets = outoffsets,tolength = tolength,offsets = offsets,offsetslength = offsetslength)
	pytest_toptr = []
	pytest_outoffsets = [0, 0, 123, 123]
	pytest_tolength = [2]
	assert toptr == pytest_toptr
	assert outoffsets == pytest_outoffsets
	assert tolength == pytest_tolength


def test_awkward_NumpyArray_unique_strings_3():
	toptr = [123, 123, 123, 123, 123, 123, 123, 123, 123, 123]
	outoffsets = [123, 123, 123, 123, 123]
	tolength = [123]
	toptr = [97, 0, 98, 97, 0, 98, 97, 0, 99, 255]
	offsets = [0, 3, 6, 9, 10]
	offsetslength = 5
	funcPy = getattr(kernels, 'awkward_NumpyArray_unique_strings')
	funcPy(toptr = toptr,outoffsets = outoffsets,tolength = tolength,offsets = offsets,offsetslength = offsetslength)
	pytest_toptr = [97, 0, 98, 97, 0, 99, 255, 0, 99, 255]
	pytest_outoffsets = [0, 3, 6, 7, 123]
	pytest_tolength = [4]
	assert toptr == pytest_toptr
	assert outoffsets == pytest_outoffsets
	assert tolength == pytest_tolength


def test_awkward_NumpyArray_unique_strings_4():
	toptr = [123, 123, 123, 123, 123]
	outoffsets = [123, 123, 123, 123, 123, 123]
	tolength = [123]
	toptr = [97, 97, 98, 98, 99]
	offsets = [0, 1, 2, 3, 4, 5]
	offsetslength = 6
	funcPy = getattr(kernels, 'awkward_NumpyArray_unique_strings')
	funcPy(toptr = toptr,outoffsets = outoffsets,tolength = tolength,offsets = offsets,offsetslength = offsetslength)
	pytest_toptr = [97, 98, 99, 98, 99]
	pytest_outoffsets = [0, 1, 2, 3, 123, 123]
	pytest_tolength = [4]
	assert toptr == pytest_toptr
	assert outoffsets == pytest_outoffsets
	assert tolength == pytest_tolength


