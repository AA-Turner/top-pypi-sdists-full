import pytest
import numpy
import kernels

def test_awkward_NumpyArray_sort_asstrings_uint8_1():
	toptr = []
	outoffsets = [123]
	fromptr = [120, 120, 122, 122]
	offsets = [2]
	offsetslength = 1
	ascending = True
	stable = True
	funcPy = getattr(kernels, 'awkward_NumpyArray_sort_asstrings_uint8')
	funcPy(toptr = toptr,outoffsets = outoffsets,fromptr = fromptr,offsets = offsets,offsetslength = offsetslength,ascending = ascending,stable = stable)
	pytest_toptr = []
	pytest_outoffsets = [0]
	assert toptr == pytest_toptr
	assert outoffsets == pytest_outoffsets


def test_awkward_NumpyArray_sort_asstrings_uint8_2():
	toptr = [123, 123, 123, 123, 123, 123, 123, 123, 123, 123]
	outoffsets = [123, 123, 123, 123, 123, 123, 123, 123]
	fromptr = [120, 120, 97, 0, 99, 97, 0, 98, 97, 255, 128, 97, 122, 122]
	offsets = [2, 5, 8, 9, 9, 10, 11, 12]
	offsetslength = 8
	ascending = True
	stable = True
	funcPy = getattr(kernels, 'awkward_NumpyArray_sort_asstrings_uint8')
	funcPy(toptr = toptr,outoffsets = outoffsets,fromptr = fromptr,offsets = offsets,offsetslength = offsetslength,ascending = ascending,stable = stable)
	pytest_toptr = [97, 97, 97, 0, 98, 97, 0, 99, 128, 255]
	pytest_outoffsets = [0, 0, 1, 2, 5, 8, 9, 10]
	assert toptr == pytest_toptr
	assert outoffsets == pytest_outoffsets


def test_awkward_NumpyArray_sort_asstrings_uint8_3():
	toptr = []
	outoffsets = [123]
	fromptr = [120, 120, 122, 122]
	offsets = [2]
	offsetslength = 1
	ascending = False
	stable = True
	funcPy = getattr(kernels, 'awkward_NumpyArray_sort_asstrings_uint8')
	funcPy(toptr = toptr,outoffsets = outoffsets,fromptr = fromptr,offsets = offsets,offsetslength = offsetslength,ascending = ascending,stable = stable)
	pytest_toptr = []
	pytest_outoffsets = [0]
	assert toptr == pytest_toptr
	assert outoffsets == pytest_outoffsets


def test_awkward_NumpyArray_sort_asstrings_uint8_4():
	toptr = [123, 123, 123, 123, 123, 123, 123, 123, 123, 123]
	outoffsets = [123, 123, 123, 123, 123, 123, 123, 123]
	fromptr = [120, 120, 97, 0, 99, 97, 0, 98, 97, 255, 128, 97, 122, 122]
	offsets = [2, 5, 8, 9, 9, 10, 11, 12]
	offsetslength = 8
	ascending = False
	stable = True
	funcPy = getattr(kernels, 'awkward_NumpyArray_sort_asstrings_uint8')
	funcPy(toptr = toptr,outoffsets = outoffsets,fromptr = fromptr,offsets = offsets,offsetslength = offsetslength,ascending = ascending,stable = stable)
	pytest_toptr = [255, 128, 97, 0, 99, 97, 0, 98, 97, 97]
	pytest_outoffsets = [0, 1, 2, 5, 8, 9, 10, 10]
	assert toptr == pytest_toptr
	assert outoffsets == pytest_outoffsets


