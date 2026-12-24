import pytest
import numpy
import kernels

def test_awkward_NumpyArray_prepare_utf8_to_utf32_padded_1():
	outmaxcodepoints = [123]
	fromptr = []
	fromoffsets = [0]
	offsetslength = 1
	funcPy = getattr(kernels, 'awkward_NumpyArray_prepare_utf8_to_utf32_padded')
	funcPy(outmaxcodepoints = outmaxcodepoints,fromptr = fromptr,fromoffsets = fromoffsets,offsetslength = offsetslength)
	pytest_outmaxcodepoints = [0]
	assert outmaxcodepoints == pytest_outmaxcodepoints


def test_awkward_NumpyArray_prepare_utf8_to_utf32_padded_2():
	outmaxcodepoints = [123]
	fromptr = []
	fromoffsets = [0, 0]
	offsetslength = 2
	funcPy = getattr(kernels, 'awkward_NumpyArray_prepare_utf8_to_utf32_padded')
	funcPy(outmaxcodepoints = outmaxcodepoints,fromptr = fromptr,fromoffsets = fromoffsets,offsetslength = offsetslength)
	pytest_outmaxcodepoints = [0]
	assert outmaxcodepoints == pytest_outmaxcodepoints


def test_awkward_NumpyArray_prepare_utf8_to_utf32_padded_3():
	outmaxcodepoints = [123]
	fromptr = [120, 120, 120, 97, 195, 169, 230, 151, 165, 230, 156, 172, 240, 159, 152, 128, 97, 0, 98]
	fromoffsets = [3, 4, 6, 12, 16, 19, 19]
	offsetslength = 7
	funcPy = getattr(kernels, 'awkward_NumpyArray_prepare_utf8_to_utf32_padded')
	funcPy(outmaxcodepoints = outmaxcodepoints,fromptr = fromptr,fromoffsets = fromoffsets,offsetslength = offsetslength)
	pytest_outmaxcodepoints = [3]
	assert outmaxcodepoints == pytest_outmaxcodepoints


def test_awkward_NumpyArray_prepare_utf8_to_utf32_padded_4():
	outmaxcodepoints = [123]
	fromptr = [97, 128]
	fromoffsets = [0, 2]
	offsetslength = 2
	funcPy = getattr(kernels, 'awkward_NumpyArray_prepare_utf8_to_utf32_padded')
	funcPy(outmaxcodepoints = outmaxcodepoints,fromptr = fromptr,fromoffsets = fromoffsets,offsetslength = offsetslength)
	pytest_outmaxcodepoints = [2]
	assert outmaxcodepoints == pytest_outmaxcodepoints


def test_awkward_NumpyArray_prepare_utf8_to_utf32_padded_5():
	outmaxcodepoints = [123]
	fromptr = [97, 195, 98, 99, 100]
	fromoffsets = [0, 2, 4, 5]
	offsetslength = 4
	funcPy = getattr(kernels, 'awkward_NumpyArray_prepare_utf8_to_utf32_padded')
	funcPy(outmaxcodepoints = outmaxcodepoints,fromptr = fromptr,fromoffsets = fromoffsets,offsetslength = offsetslength)
	pytest_outmaxcodepoints = [2]
	assert outmaxcodepoints == pytest_outmaxcodepoints


def test_awkward_NumpyArray_prepare_utf8_to_utf32_padded_6():
	outmaxcodepoints = [123]
	fromptr = [230, 151, 120, 121, 122]
	fromoffsets = [0, 2, 5, 5]
	offsetslength = 4
	funcPy = getattr(kernels, 'awkward_NumpyArray_prepare_utf8_to_utf32_padded')
	funcPy(outmaxcodepoints = outmaxcodepoints,fromptr = fromptr,fromoffsets = fromoffsets,offsetslength = offsetslength)
	pytest_outmaxcodepoints = [3]
	assert outmaxcodepoints == pytest_outmaxcodepoints


def test_awkward_NumpyArray_prepare_utf8_to_utf32_padded_7():
	outmaxcodepoints = [123]
	fromptr = [97, 98, 99, 240, 159, 152]
	fromoffsets = [0, 2, 6]
	offsetslength = 3
	funcPy = getattr(kernels, 'awkward_NumpyArray_prepare_utf8_to_utf32_padded')
	funcPy(outmaxcodepoints = outmaxcodepoints,fromptr = fromptr,fromoffsets = fromoffsets,offsetslength = offsetslength)
	pytest_outmaxcodepoints = [2]
	assert outmaxcodepoints == pytest_outmaxcodepoints


def test_awkward_NumpyArray_prepare_utf8_to_utf32_padded_8():
	outmaxcodepoints = [123]
	fromptr = [97, 255, 98, 128, 191]
	fromoffsets = [0, 3, 5]
	offsetslength = 3
	funcPy = getattr(kernels, 'awkward_NumpyArray_prepare_utf8_to_utf32_padded')
	funcPy(outmaxcodepoints = outmaxcodepoints,fromptr = fromptr,fromoffsets = fromoffsets,offsetslength = offsetslength)
	pytest_outmaxcodepoints = [3]
	assert outmaxcodepoints == pytest_outmaxcodepoints


