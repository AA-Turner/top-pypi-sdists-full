"""Pure-FASM compiled `math` stdlib module (x87/SSE2 intrinsics + compiled Python helpers)."""

from __future__ import annotations

from _pyfasmc_native import (
    math_atan2,
    math_ceil,
    math_cos,
    math_exp,
    math_fabs,
    math_floor,
    math_isfinite,
    math_isinf,
    math_isnan,
    math_log,
    math_log2,
    math_log10,
    math_pow,
    math_sin,
    math_sqrt,
    math_tan,
    math_trunc,
)

pi: float = 3.141592653589793
e: float = 2.718281828459045
tau: float = 6.283185307179586
inf: float = 1e309
nan: float = 1e309 - 1e309


def sqrt(x: float) -> float:
    return math_sqrt(x)


def fabs(x: float) -> float:
    return math_fabs(x)


def floor(x: float) -> int:
    return math_floor(x)


def ceil(x: float) -> int:
    return math_ceil(x)


def trunc(x: float) -> int:
    return math_trunc(x)


def isnan(x: float) -> bool:
    return math_isnan(x)


def isinf(x: float) -> bool:
    return math_isinf(x)


def isfinite(x: float) -> bool:
    return math_isfinite(x)


def sin(x: float) -> float:
    return math_sin(x)


def cos(x: float) -> float:
    return math_cos(x)


def tan(x: float) -> float:
    return math_tan(x)


def atan2(y: float, x: float) -> float:
    return math_atan2(y, x)


def atan(x: float) -> float:
    return math_atan2(x, 1.0)


def asin(x: float) -> float:
    if x < -1.0 or x > 1.0:
        raise ValueError("math domain error")
    return math_atan2(x, math_sqrt(1.0 - x * x))


def acos(x: float) -> float:
    if x < -1.0 or x > 1.0:
        raise ValueError("math domain error")
    return math_atan2(math_sqrt(1.0 - x * x), x)


def exp(x: float) -> float:
    return math_exp(x)


def sinh(x: float) -> float:
    if x > 700.0:
        return inf
    if x < -700.0:
        return -inf
    ex: float = math_exp(x)
    return 0.5 * (ex - 1.0 / ex)


def cosh(x: float) -> float:
    ax: float = math_fabs(x)
    if ax > 700.0:
        return inf
    ex: float = math_exp(ax)
    return 0.5 * (ex + 1.0 / ex)


def tanh(x: float) -> float:
    if x > 20.0:
        return 1.0
    if x < -20.0:
        return -1.0
    e2: float = math_exp(2.0 * x)
    return (e2 - 1.0) / (e2 + 1.0)


def log(x: float, base: float = -1.0) -> float:
    if base != -1.0:
        return math_log(x) / math_log(base)
    return math_log(x)


def log2(x: float) -> float:
    return math_log2(x)


def log10(x: float) -> float:
    return math_log10(x)


def pow(x: float, y: float) -> float:
    return math_pow(x, y)


def degrees(x: float) -> float:
    return x * (180.0 / pi)


def radians(x: float) -> float:
    return x * (pi / 180.0)


def hypot(x: float, y: float) -> float:
    return math_sqrt(x * x + y * y)


def copysign(x: float, y: float) -> float:
    mag: float = math_fabs(x)
    return -mag if y < 0.0 else mag


def isclose(a: float, b: float, rel_tol: float = 1e-09, abs_tol: float = 0.0) -> bool:
    if a == b:
        return True
    if math_isinf(a) or math_isinf(b) or math_isnan(a) or math_isnan(b):
        return False
    diff: float = math_fabs(a - b)
    scale: float = math_fabs(a) if math_fabs(a) >= math_fabs(b) else math_fabs(b)
    rel_limit: float = rel_tol * scale
    limit: float = rel_limit if rel_limit >= abs_tol else abs_tol
    return diff <= limit


def gcd(a: int, b: int) -> int:
    x: int = -a if a < 0 else a
    y: int = -b if b < 0 else b
    while y != 0:
        t: int = x % y
        x = y
        y = t
    return x


def lcm(a: int, b: int) -> int:
    if a == 0 or b == 0:
        return 0
    g: int = gcd(a, b)
    prod: int = (a // g) * b
    return -prod if prod < 0 else prod


def factorial(n: int) -> int:
    if n < 0:
        raise ValueError("factorial() not defined for negative values")
    acc: int = 1
    i: int = 2
    while i <= n:
        acc *= i
        i += 1
    return acc


def prod(xs: list[float], start: float = 1.0) -> float:
    acc: float = start
    for x in xs:
        acc *= x
    return acc


def fsum(xs: list[float]) -> float:
    """Shewchuk's exact partial-sum floating-point summation matching CPython `math.fsum`."""
    partials: list[float] = []
    for raw in xs:
        x: float = raw
        i: int = 0
        for y_raw in partials:
            y: float = y_raw
            a: float = x
            b: float = y
            if math_fabs(a) < math_fabs(b):
                tmp: float = a
                a = b
                b = tmp
            hi: float = a + b
            lo: float = b - (hi - a)
            if lo != 0.0:
                partials[i] = lo
                i += 1
            x = hi
        if i < len(partials):
            partials[i] = x
            del_count: int = len(partials) - (i + 1)
            k: int = 0
            while k < del_count:
                partials.pop()
                k += 1
        else:
            partials.append(x)
    total: float = 0.0
    for p in partials:
        total += p
    return total
