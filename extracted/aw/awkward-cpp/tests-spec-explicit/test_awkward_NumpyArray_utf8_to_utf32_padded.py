import pytest
import numpy
import kernels

def test_awkward_NumpyArray_utf8_to_utf32_padded_1():
	toptr = []
	fromptr = []
	fromoffsets = [0]
	offsetslength = 1
	maxcodepoints = 0
	funcPy = getattr(kernels, 'awkward_NumpyArray_utf8_to_utf32_padded')
	funcPy(toptr = toptr,fromptr = fromptr,fromoffsets = fromoffsets,offsetslength = offsetslength,maxcodepoints = maxcodepoints)
	pytest_toptr = []
	assert toptr == pytest_toptr


def test_awkward_NumpyArray_utf8_to_utf32_padded_2():
	toptr = []
	fromptr = []
	fromoffsets = [0, 0]
	offsetslength = 2
	maxcodepoints = 0
	funcPy = getattr(kernels, 'awkward_NumpyArray_utf8_to_utf32_padded')
	funcPy(toptr = toptr,fromptr = fromptr,fromoffsets = fromoffsets,offsetslength = offsetslength,maxcodepoints = maxcodepoints)
	pytest_toptr = []
	assert toptr == pytest_toptr


def test_awkward_NumpyArray_utf8_to_utf32_padded_3():
	toptr = [123, 123, 123, 123, 123, 123, 123, 123, 123, 123, 123, 123, 123, 123, 123, 123, 123, 123]
	fromptr = [120, 120, 120, 97, 195, 169, 230, 151, 165, 230, 156, 172, 240, 159, 152, 128, 97, 0, 98]
	fromoffsets = [3, 4, 6, 12, 16, 19, 19]
	offsetslength = 7
	maxcodepoints = 3
	funcPy = getattr(kernels, 'awkward_NumpyArray_utf8_to_utf32_padded')
	funcPy(toptr = toptr,fromptr = fromptr,fromoffsets = fromoffsets,offsetslength = offsetslength,maxcodepoints = maxcodepoints)
	pytest_toptr = [97, 0, 0, 233, 0, 0, 26085, 26412, 0, 128512, 0, 0, 97, 0, 98, 0, 0, 0]
	assert toptr == pytest_toptr


def test_awkward_NumpyArray_utf8_to_utf32_padded_4():
	toptr = [123, 123]
	fromptr = [97, 128]
	fromoffsets = [0, 2]
	offsetslength = 2
	maxcodepoints = 2
	funcPy = getattr(kernels, 'awkward_NumpyArray_utf8_to_utf32_padded')
	funcPy(toptr = toptr,fromptr = fromptr,fromoffsets = fromoffsets,offsetslength = offsetslength,maxcodepoints = maxcodepoints)
	pytest_toptr = [97, 65533]
	assert toptr == pytest_toptr


def test_awkward_NumpyArray_utf8_to_utf32_padded_5():
	toptr = [123, 123, 123, 123, 123, 123]
	fromptr = [97, 195, 98, 99, 100]
	fromoffsets = [0, 2, 4, 5]
	offsetslength = 4
	maxcodepoints = 2
	funcPy = getattr(kernels, 'awkward_NumpyArray_utf8_to_utf32_padded')
	funcPy(toptr = toptr,fromptr = fromptr,fromoffsets = fromoffsets,offsetslength = offsetslength,maxcodepoints = maxcodepoints)
	pytest_toptr = [97, 65533, 98, 99, 100, 0]
	assert toptr == pytest_toptr


def test_awkward_NumpyArray_utf8_to_utf32_padded_6():
	toptr = [123, 123, 123, 123, 123, 123, 123, 123, 123]
	fromptr = [230, 151, 120, 121, 122]
	fromoffsets = [0, 2, 5, 5]
	offsetslength = 4
	maxcodepoints = 3
	funcPy = getattr(kernels, 'awkward_NumpyArray_utf8_to_utf32_padded')
	funcPy(toptr = toptr,fromptr = fromptr,fromoffsets = fromoffsets,offsetslength = offsetslength,maxcodepoints = maxcodepoints)
	pytest_toptr = [65533, 0, 0, 120, 121, 122, 0, 0, 0]
	assert toptr == pytest_toptr


def test_awkward_NumpyArray_utf8_to_utf32_padded_7():
	toptr = [123, 123, 123, 123]
	fromptr = [97, 98, 99, 240, 159, 152]
	fromoffsets = [0, 2, 6]
	offsetslength = 3
	maxcodepoints = 2
	funcPy = getattr(kernels, 'awkward_NumpyArray_utf8_to_utf32_padded')
	funcPy(toptr = toptr,fromptr = fromptr,fromoffsets = fromoffsets,offsetslength = offsetslength,maxcodepoints = maxcodepoints)
	pytest_toptr = [97, 98, 99, 65533]
	assert toptr == pytest_toptr


def test_awkward_NumpyArray_utf8_to_utf32_padded_8():
	toptr = [123, 123, 123, 123, 123, 123]
	fromptr = [97, 255, 98, 128, 191]
	fromoffsets = [0, 3, 5]
	offsetslength = 3
	maxcodepoints = 3
	funcPy = getattr(kernels, 'awkward_NumpyArray_utf8_to_utf32_padded')
	funcPy(toptr = toptr,fromptr = fromptr,fromoffsets = fromoffsets,offsetslength = offsetslength,maxcodepoints = maxcodepoints)
	pytest_toptr = [97, 65533, 98, 65533, 65533, 0]
	assert toptr == pytest_toptr


