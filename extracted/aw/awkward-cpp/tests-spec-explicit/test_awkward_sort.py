import pytest
import numpy
import kernels

def test_awkward_sort_1():
	toptr = [123, 123, 123, 123, 123, 123, 123]
	toptr = [1, 1, 1, 1, 1, 1, 1]
	fromptr = [0, 0, 1, 0, 1, 0, 0]
	offsets = [2, 4, 4, 6]
	offsetslength = 4
	length = 7
	ascending = True
	stable = True
	funcPy = getattr(kernels, 'awkward_sort')
	funcPy(toptr = toptr,fromptr = fromptr,offsets = offsets,offsetslength = offsetslength,length = length,ascending = ascending,stable = stable)
	pytest_toptr = [0, 0, 0, 1, 0, 1, 1]
	assert toptr == pytest_toptr


def test_awkward_sort_2():
	toptr = [123, 123, 123, 123, 123, 123, 123]
	toptr = [1, 1, 1, 1, 1, 1, 1]
	fromptr = [0, 0, 1, 0, 1, 0, 0]
	offsets = [2, 4, 4, 6]
	offsetslength = 4
	length = 7
	ascending = False
	stable = True
	funcPy = getattr(kernels, 'awkward_sort')
	funcPy(toptr = toptr,fromptr = fromptr,offsets = offsets,offsetslength = offsetslength,length = length,ascending = ascending,stable = stable)
	pytest_toptr = [0, 0, 1, 0, 1, 0, 1]
	assert toptr == pytest_toptr


def test_awkward_sort_3():
	toptr = [123, 123, 123, 123, 123, 123, 123]
	toptr = [1, 1, 1, 1, 1, 1, 1]
	fromptr = [0, 0, 1, 0, 1, 0, 0]
	offsets = [2, 1]
	offsetslength = 2
	length = 7
	ascending = True
	stable = True
	funcPy = getattr(kernels, 'awkward_sort')
	with pytest.raises(Exception):
		funcPy(toptr = toptr,fromptr = fromptr,offsets = offsets,offsetslength = offsetslength,length = length,ascending = ascending,stable = stable)


def test_awkward_sort_4():
	toptr = [123, 123, 123, 123, 123]
	toptr = [1, 1, 1, 1, 1]
	fromptr = [1, 0, 0, 1, 1]
	offsets = [0, 2]
	offsetslength = 2
	length = -1
	ascending = True
	stable = True
	funcPy = getattr(kernels, 'awkward_sort')
	with pytest.raises(Exception):
		funcPy(toptr = toptr,fromptr = fromptr,offsets = offsets,offsetslength = offsetslength,length = length,ascending = ascending,stable = stable)


def test_awkward_sort_5():
	toptr = [123, 123, 123, 123, 123]
	toptr = [1, 1, 1, 1, 1]
	fromptr = [1, 0, 0, 1, 1]
	offsets = [0]
	offsetslength = -1
	length = 5
	ascending = True
	stable = True
	funcPy = getattr(kernels, 'awkward_sort')
	with pytest.raises(Exception):
		funcPy(toptr = toptr,fromptr = fromptr,offsets = offsets,offsetslength = offsetslength,length = length,ascending = ascending,stable = stable)


def test_awkward_sort_6():
	toptr = [123, 123, 123, 123, 123]
	toptr = [1, 1, 1, 1, 1]
	fromptr = [1, 0, 0, 1, 1]
	offsets = [1, 2]
	offsetslength = 2
	length = 5
	ascending = True
	stable = True
	funcPy = getattr(kernels, 'awkward_sort')
	funcPy(toptr = toptr,fromptr = fromptr,offsets = offsets,offsetslength = offsetslength,length = length,ascending = ascending,stable = stable)
	pytest_toptr = [1, 0, 1, 1, 1]
	assert toptr == pytest_toptr


def test_awkward_sort_7():
	toptr = [123, 123, 123, 123, 123]
	toptr = [1, 1, 1, 1, 1]
	fromptr = [1, 0, 0, 1, 1]
	offsets = [0, 3, 2]
	offsetslength = 3
	length = 5
	ascending = True
	stable = True
	funcPy = getattr(kernels, 'awkward_sort')
	with pytest.raises(Exception):
		funcPy(toptr = toptr,fromptr = fromptr,offsets = offsets,offsetslength = offsetslength,length = length,ascending = ascending,stable = stable)


def test_awkward_sort_8():
	toptr = [123, 123, 123, 123, 123]
	toptr = [1, 1, 1, 1, 1]
	fromptr = [1, 0, 0, 1, 1]
	offsets = [0, 6]
	offsetslength = 2
	length = 5
	ascending = True
	stable = True
	funcPy = getattr(kernels, 'awkward_sort')
	with pytest.raises(Exception):
		funcPy(toptr = toptr,fromptr = fromptr,offsets = offsets,offsetslength = offsetslength,length = length,ascending = ascending,stable = stable)


def test_awkward_sort_9():
	toptr = [123, 123, 123, 123, 123]
	toptr = [1, 1, 1, 1, 1]
	fromptr = [1, 0, 0, 1, 1]
	offsets = [0, 2]
	offsetslength = 2
	length = 5
	ascending = True
	stable = True
	funcPy = getattr(kernels, 'awkward_sort')
	funcPy(toptr = toptr,fromptr = fromptr,offsets = offsets,offsetslength = offsetslength,length = length,ascending = ascending,stable = stable)
	pytest_toptr = [0, 1, 1, 1, 1]
	assert toptr == pytest_toptr


def test_awkward_sort_10():
	toptr = [123, 123, 123, 123, 123]
	toptr = [1, 1, 1, 1, 1]
	fromptr = [1, 0, 0, 1, 1]
	offsets = [0, 0, 0]
	offsetslength = 3
	length = 5
	ascending = True
	stable = True
	funcPy = getattr(kernels, 'awkward_sort')
	funcPy(toptr = toptr,fromptr = fromptr,offsets = offsets,offsetslength = offsetslength,length = length,ascending = ascending,stable = stable)
	pytest_toptr = [1, 1, 1, 1, 1]
	assert toptr == pytest_toptr


def test_awkward_sort_11():
	toptr = [123, 123, 123, 123, 123]
	toptr = [1, 1, 1, 1, 1]
	fromptr = [1, 0, 0, 1, 1]
	offsets = [0, 2, 5]
	offsetslength = 2
	length = 5
	ascending = True
	stable = True
	funcPy = getattr(kernels, 'awkward_sort')
	funcPy(toptr = toptr,fromptr = fromptr,offsets = offsets,offsetslength = offsetslength,length = length,ascending = ascending,stable = stable)
	pytest_toptr = [0, 1, 1, 1, 1]
	assert toptr == pytest_toptr


def test_awkward_sort_12():
	toptr = []
	fromptr = []
	offsets = []
	offsetslength = 0
	length = 1
	ascending = True
	stable = True
	funcPy = getattr(kernels, 'awkward_sort')
	funcPy(toptr = toptr,fromptr = fromptr,offsets = offsets,offsetslength = offsetslength,length = length,ascending = ascending,stable = stable)
	pytest_toptr = []
	assert toptr == pytest_toptr


def test_awkward_sort_13():
	toptr = [123, 123, 123, 123, 123, 123, 123]
	fromptr = [8, 6, 7, 5, 3, 0, 9]
	offsets = [0, 3, 3, 7]
	offsetslength = 4
	length = 7
	ascending = True
	stable = True
	funcPy = getattr(kernels, 'awkward_sort')
	funcPy(toptr = toptr,fromptr = fromptr,offsets = offsets,offsetslength = offsetslength,length = length,ascending = ascending,stable = stable)
	pytest_toptr = [6, 7, 8, 0, 3, 5, 9]
	assert toptr == pytest_toptr


def test_awkward_sort_14():
	toptr = [123, 123, 123, 123, 123, 123, 123]
	fromptr = [8, 6, 7, 5, 3, 0, 9]
	offsets = [0, 3, 3, 7]
	offsetslength = 4
	length = 7
	ascending = False
	stable = True
	funcPy = getattr(kernels, 'awkward_sort')
	funcPy(toptr = toptr,fromptr = fromptr,offsets = offsets,offsetslength = offsetslength,length = length,ascending = ascending,stable = stable)
	pytest_toptr = [8, 7, 6, 9, 5, 3, 0]
	assert toptr == pytest_toptr


def test_awkward_sort_15():
	toptr = [123, 123, 123, 123, 123, 123, 123]
	fromptr = [8, 6, 7, 5, 3, 0, 9]
	offsets = [0, 3, 3, 7]
	offsetslength = 4
	length = 7
	ascending = True
	stable = False
	funcPy = getattr(kernels, 'awkward_sort')
	funcPy(toptr = toptr,fromptr = fromptr,offsets = offsets,offsetslength = offsetslength,length = length,ascending = ascending,stable = stable)
	pytest_toptr = [6, 7, 8, 0, 3, 5, 9]
	assert toptr == pytest_toptr


def test_awkward_sort_16():
	toptr = [123, 123, 123, 123, 123, 123, 123]
	fromptr = [8, 6, 7, 5, 3, 0, 9]
	offsets = [0, 3, 3, 7]
	offsetslength = 4
	length = 7
	ascending = False
	stable = False
	funcPy = getattr(kernels, 'awkward_sort')
	funcPy(toptr = toptr,fromptr = fromptr,offsets = offsets,offsetslength = offsetslength,length = length,ascending = ascending,stable = stable)
	pytest_toptr = [8, 7, 6, 9, 5, 3, 0]
	assert toptr == pytest_toptr


