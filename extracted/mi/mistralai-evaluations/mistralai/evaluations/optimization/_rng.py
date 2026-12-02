"""A tiny deterministic PRNG — pure integer arithmetic, safe in the workflow sandbox.

The Temporal workflow sandbox forbids ``random`` (and ``time``), so both runtimes use this
seeded generator instead. Given the same seed it produces the same stream, which is what
makes an optimization run reproducible (dataset split, minibatch sampling, parent
selection, tie-breaks). Uses splitmix64 — small, well-distributed, no imports.
"""

_MASK = 0xFFFFFFFFFFFFFFFF
_GOLDEN = 0x9E3779B97F4A7C15


class DeterministicRng:
    """Seeded PRNG with just the primitives the optimizer needs."""

    def __init__(self, seed: int) -> None:
        self._state = (int(seed) ^ _GOLDEN) & _MASK

    def _next(self) -> int:
        self._state = (self._state + _GOLDEN) & _MASK
        z = self._state
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & _MASK
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & _MASK
        return (z ^ (z >> 31)) & _MASK

    def random(self) -> float:
        """A float in [0, 1)."""
        return (self._next() >> 11) / (1 << 53)

    def randint(self, lo: int, hi: int) -> int:
        """An int in [lo, hi] (inclusive)."""
        return lo + self._next() % (hi - lo + 1)

    def shuffle(self, items: list) -> None:
        """In-place Fisher-Yates shuffle."""
        for i in range(len(items) - 1, 0, -1):
            j = self._next() % (i + 1)
            items[i], items[j] = items[j], items[i]

    def sample(self, n: int, k: int) -> list[int]:
        """``k`` distinct indices drawn from ``range(n)``, returned sorted."""
        k = min(k, n)
        idx = list(range(n))
        for i in range(k):
            j = i + self._next() % (n - i)
            idx[i], idx[j] = idx[j], idx[i]
        return sorted(idx[:k])

    def choice_weighted(self, weights: list[float]) -> int:
        """Index sampled with probability proportional to ``weights``."""
        if not weights:
            msg = "choice_weighted requires a non-empty weights list"
            raise ValueError(msg)
        total = sum(weights)
        if total <= 0:
            return self._next() % len(weights)
        threshold = self.random() * total
        acc = 0.0
        for i, w in enumerate(weights):
            acc += w
            if threshold <= acc:
                return i
        return len(weights) - 1
