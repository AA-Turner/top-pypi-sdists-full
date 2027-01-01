"""Pure-FASM compiled `random` module (deterministic splitmix64 PRNG class)."""

from __future__ import annotations

import math

from _pyfasmc_native import rng_next_u64, rng_seed


def _lshr(val: int, shift: int) -> int:
    if shift == 0:
        return val
    return (val >> shift) & ((1 << (64 - shift)) - 1)


def _mul64(a: int, b: int) -> int:
    # 64-bit two's-complement multiplication wraps modulo 2^64 natively in x86-64.
    return a * b


_SPLITMIX_GAMMA: int = -7046029254386353131  # 0x9E3779B97F4A7C15
_SPLITMIX_M1: int = -4658895280553007687  # 0xBF58476D1CE4E5B9
_SPLITMIX_M2: int = -7723592293110705685  # 0x94D049BB133111EB


class Random:
    """Deterministic 64-bit PRNG with explicit state (no hidden mutable globals)."""

    state: int

    def __init__(self, seed: int = 1) -> None:
        self.state = seed

    def seed(self, value: int) -> None:
        self.state = value

    def next_u64(self) -> int:
        # splitmix64 transition
        self.state = self.state + _SPLITMIX_GAMMA
        z: int = self.state
        z = _mul64(z ^ _lshr(z, 30), _SPLITMIX_M1)
        z = _mul64(z ^ _lshr(z, 27), _SPLITMIX_M2)
        return z ^ _lshr(z, 31)

    def random(self) -> float:
        # Top 53 bits mapped to [0.0, 1.0)
        raw: int = _lshr(self.next_u64(), 11)
        return raw / 9007199254740992.0

    def randint(self, a: int, b: int) -> int:
        if a > b:
            raise ValueError("empty range for randint()")
        span: int = b - a + 1
        val: int = _lshr(self.next_u64(), 1)
        return a + (val % span)

    def randrange(self, start: int, stop: int = -1, step: int = 1) -> int:
        if stop == -1 and step == 1 and start > 0:
            return self.randint(0, start - 1)
        if step == 0:
            raise ValueError("zero step for randrange()")
        if step > 0:
            if start >= stop:
                raise ValueError("empty range for randrange()")
            n: int = (stop - start + step - 1) // step
            return start + self.randint(0, n - 1) * step
        if start <= stop:
            raise ValueError("empty range for randrange()")
        n_neg: int = (start - stop - step - 1) // (-step)
        return start + self.randint(0, n_neg - 1) * step

    def uniform(self, a: float, b: float) -> float:
        return a + (b - a) * self.random()

    def choice_int(self, seq: list[int]) -> int:
        n: int = len(seq)
        if n == 0:
            raise IndexError("cannot choose from an empty sequence")
        return seq[self.randint(0, n - 1)]

    def choice_str(self, seq: list[str]) -> str:
        n: int = len(seq)
        if n == 0:
            raise IndexError("cannot choose from an empty sequence")
        return seq[self.randint(0, n - 1)]


def seed(value: int) -> None:
    rng_seed(value)


def random() -> float:
    raw: int = _lshr(rng_next_u64(), 11)
    return raw / 9007199254740992.0


def randint(a: int, b: int) -> int:
    if a > b:
        raise ValueError("empty range for randint()")
    span: int = b - a + 1
    val: int = _lshr(rng_next_u64(), 1)
    return a + (val % span)


def randrange(start: int, stop: int = -1, step: int = 1) -> int:
    if stop == -1 and step == 1 and start > 0:
        return randint(0, start - 1)
    if step == 0:
        raise ValueError("zero step for randrange()")
    if step > 0:
        if start >= stop:
            raise ValueError("empty range for randrange()")
        n: int = (stop - start + step - 1) // step
        return start + randint(0, n - 1) * step
    if start <= stop:
        raise ValueError("empty range for randrange()")
    n_neg: int = (start - stop - step - 1) // (-step)
    return start + randint(0, n_neg - 1) * step


def gauss(mu: float = 0.0, sigma: float = 1.0) -> float:
    u1: float = random()
    while u1 <= 1e-12:
        u1 = random()
    u2: float = random()
    z: float = math.sqrt(-2.0 * math.log(u1)) * math.cos(math.tau * u2)
    return mu + sigma * z


def uniform(a: float, b: float) -> float:
    return a + (b - a) * random()


def choice_int(seq: list[int]) -> int:
    n: int = len(seq)
    if n == 0:
        raise IndexError("cannot choose from an empty sequence")
    return seq[randint(0, n - 1)]


def choice_str(seq: list[str]) -> str:
    n: int = len(seq)
    if n == 0:
        raise IndexError("cannot choose from an empty sequence")
    return seq[randint(0, n - 1)]


def choice_float(seq: list[float]) -> float:
    n: int = len(seq)
    if n == 0:
        raise IndexError("cannot choose from an empty sequence")
    return seq[randint(0, n - 1)]


def choices(population: list[str], weights: list[float], k: int = 1) -> list[str]:
    n: int = len(population)
    if n == 0 or n != len(weights):
        raise ValueError("population and weights must have equal non-zero length")
    total: float = 0.0
    for w in weights:
        total += w
    if total <= 0.0:
        raise ValueError("total weight must be greater than zero")
    out: list[str] = []
    step: int = 0
    while step < k:
        target: float = random() * total
        acc: float = 0.0
        chosen: int = n - 1
        i: int = 0
        while i < n:
            acc += weights[i]
            if target < acc:
                chosen = i
                break
            i += 1
        out.append(population[chosen])
        step += 1
    return out


def shuffle(seq: list[int]) -> None:
    i: int = len(seq) - 1
    while i > 0:
        j: int = randint(0, i)
        tmp: int = seq[i]
        seq[i] = seq[j]
        seq[j] = tmp
        i -= 1


def choice(seq: list[int]) -> int:
    return choice_int(seq)


def choices_int(population: list[str], weights: list[int], k: int = 1) -> list[str]:
    fw: list[float] = [float(w) for w in weights]
    return choices(population, fw, k)


def sample(seq: list[int], k: int) -> list[int]:
    if k < 0 or k > len(seq):
        raise ValueError("Sample larger than population or is negative")
    pool: list[int] = list(seq)
    out: list[int] = []
    i: int = 0
    while i < k:
        j: int = randint(i, len(pool) - 1)
        val: int = pool[j]
        pool[j] = pool[i]
        pool[i] = val
        out.append(val)
        i += 1
    return out
