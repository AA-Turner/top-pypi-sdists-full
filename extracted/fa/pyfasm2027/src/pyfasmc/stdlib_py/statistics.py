"""Pure-FASM compiled `statistics` stdlib module (imports `math`)."""

from __future__ import annotations

from math import sqrt


def mean(data: list[float]) -> float:
    n: int = len(data)
    if n == 0:
        raise ValueError("mean requires at least one data point")
    total: float = 0.0
    for x in data:
        total += x
    return total / n


def median(data: list[float]) -> float:
    n: int = len(data)
    if n == 0:
        raise ValueError("no median for empty data")
    ordered: list[float] = sorted(data)
    mid: int = n // 2
    if n % 2 == 1:
        return ordered[mid]
    return (ordered[mid - 1] + ordered[mid]) / 2.0


def variance(data: list[float]) -> float:
    n: int = len(data)
    if n < 2:
        raise ValueError("variance requires at least two data points")
    m: float = mean(data)
    acc: float = 0.0
    for x in data:
        d: float = x - m
        acc += d * d
    return acc / (n - 1)


def stdev(data: list[float]) -> float:
    return sqrt(variance(data))
