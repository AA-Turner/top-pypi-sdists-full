import pytest
import numpy
import kernels

def test_awkward_argsort_1():
	toptr = [123, 123, 123, 123, 123, 123, 123]
	toptr = [-1, -1, -1, -1, -1, -1, -1]
	fromptr = [0, 0, 1, 0, 1, 0, 0]
	offsets = [2, 4, 4, 6]
	offsetslength = 4
	length = 7
	ascending = True
	stable = True
	funcPy = getattr(kernels, 'awkward_argsort')
	funcPy(toptr = toptr,fromptr = fromptr,offsets = offsets,offsetslength = offsetslength,length = length,ascending = ascending,stable = stable)
	pytest_toptr = [0, 1, 1, 0, 1, 0, 6]
	assert toptr == pytest_toptr


def test_awkward_argsort_2():
	toptr = [123, 123, 123, 123, 123, 123, 123]
	toptr = [-1, -1, -1, -1, -1, -1, -1]
	fromptr = [0, 0, 1, 0, 1, 0, 0]
	offsets = [2, 4, 4, 6]
	offsetslength = 4
	length = 7
	ascending = False
	stable = True
	funcPy = getattr(kernels, 'awkward_argsort')
	funcPy(toptr = toptr,fromptr = fromptr,offsets = offsets,offsetslength = offsetslength,length = length,ascending = ascending,stable = stable)
	pytest_toptr = [0, 1, 0, 1, 0, 1, 6]
	assert toptr == pytest_toptr


def test_awkward_argsort_3():
	toptr = [123, 123, 123, 123, 123, 123, 123]
	toptr = [-1, -1, -1, -1, -1, -1, -1]
	fromptr = [0, 0, 1, 0, 1, 0, 0]
	offsets = [2, 1]
	offsetslength = 2
	length = 7
	ascending = True
	stable = True
	funcPy = getattr(kernels, 'awkward_argsort')
	with pytest.raises(Exception):
		funcPy(toptr = toptr,fromptr = fromptr,offsets = offsets,offsetslength = offsetslength,length = length,ascending = ascending,stable = stable)


def test_awkward_argsort_4():
	toptr = [123, 123, 123, 123, 123]
	toptr = [1, 1, 1, 1, 1]
	fromptr = [1, 0, 0, 1, 1]
	offsets = [0, 2]
	offsetslength = 2
	length = -1
	ascending = True
	stable = True
	funcPy = getattr(kernels, 'awkward_argsort')
	with pytest.raises(Exception):
		funcPy(toptr = toptr,fromptr = fromptr,offsets = offsets,offsetslength = offsetslength,length = length,ascending = ascending,stable = stable)


def test_awkward_argsort_5():
	toptr = [123, 123, 123, 123, 123]
	toptr = [1, 1, 1, 1, 1]
	fromptr = [1, 0, 0, 1, 1]
	offsets = [0]
	offsetslength = -1
	length = 5
	ascending = True
	stable = True
	funcPy = getattr(kernels, 'awkward_argsort')
	with pytest.raises(Exception):
		funcPy(toptr = toptr,fromptr = fromptr,offsets = offsets,offsetslength = offsetslength,length = length,ascending = ascending,stable = stable)


def test_awkward_argsort_6():
	toptr = [123, 123, 123, 123, 123]
	toptr = [1, 1, 1, 1, 1]
	fromptr = [1, 0, 0, 1, 1]
	offsets = [1, 2]
	offsetslength = 2
	length = 5
	ascending = True
	stable = True
	funcPy = getattr(kernels, 'awkward_argsort')
	funcPy(toptr = toptr,fromptr = fromptr,offsets = offsets,offsetslength = offsetslength,length = length,ascending = ascending,stable = stable)
	pytest_toptr = [0, 0, 2, 3, 4]
	assert toptr == pytest_toptr


def test_awkward_argsort_7():
	toptr = [123, 123, 123, 123, 123]
	toptr = [1, 1, 1, 1, 1]
	fromptr = [1, 0, 0, 1, 1]
	offsets = [0, 3, 2]
	offsetslength = 3
	length = 5
	ascending = True
	stable = True
	funcPy = getattr(kernels, 'awkward_argsort')
	with pytest.raises(Exception):
		funcPy(toptr = toptr,fromptr = fromptr,offsets = offsets,offsetslength = offsetslength,length = length,ascending = ascending,stable = stable)


def test_awkward_argsort_8():
	toptr = [123, 123, 123, 123, 123]
	toptr = [1, 1, 1, 1, 1]
	fromptr = [1, 0, 0, 1, 1]
	offsets = [0, 6]
	offsetslength = 2
	length = 5
	ascending = True
	stable = True
	funcPy = getattr(kernels, 'awkward_argsort')
	with pytest.raises(Exception):
		funcPy(toptr = toptr,fromptr = fromptr,offsets = offsets,offsetslength = offsetslength,length = length,ascending = ascending,stable = stable)


def test_awkward_argsort_9():
	toptr = [123, 123, 123, 123, 123]
	toptr = [-1, -1, -1, -1, -1]
	fromptr = [1, 0, 0, 1, 1]
	offsets = [0, 2]
	offsetslength = 2
	length = 5
	ascending = True
	stable = True
	funcPy = getattr(kernels, 'awkward_argsort')
	funcPy(toptr = toptr,fromptr = fromptr,offsets = offsets,offsetslength = offsetslength,length = length,ascending = ascending,stable = stable)
	pytest_toptr = [1, 0, 2, 3, 4]
	assert toptr == pytest_toptr


def test_awkward_argsort_10():
	toptr = [123, 123, 123, 123, 123]
	toptr = [-1, -1, -1, -1, -1]
	fromptr = [1, 0, 0, 1, 1]
	offsets = [0, 0, 0]
	offsetslength = 3
	length = 5
	ascending = True
	stable = True
	funcPy = getattr(kernels, 'awkward_argsort')
	funcPy(toptr = toptr,fromptr = fromptr,offsets = offsets,offsetslength = offsetslength,length = length,ascending = ascending,stable = stable)
	pytest_toptr = [0, 1, 2, 3, 4]
	assert toptr == pytest_toptr


def test_awkward_argsort_11():
	toptr = [123, 123, 123, 123, 123]
	toptr = [-1, -1, -1, -1, -1]
	fromptr = [1, 0, 0, 1, 1]
	offsets = [0, 2, 5]
	offsetslength = 2
	length = 5
	ascending = True
	stable = True
	funcPy = getattr(kernels, 'awkward_argsort')
	funcPy(toptr = toptr,fromptr = fromptr,offsets = offsets,offsetslength = offsetslength,length = length,ascending = ascending,stable = stable)
	pytest_toptr = [1, 0, 2, 3, 4]
	assert toptr == pytest_toptr


