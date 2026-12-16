"""Pareto-frontier helpers (pure, deterministic — unit-testable without a network).

GEPA keeps an *archive* of non-dominated candidates over their **per-instance** scores on
the fixed D_pareto set (not a single scalar), so it retains prompts that win on *different*
records instead of collapsing to one local optimum. Because every candidate is scored on
the same D_pareto records, their ``instance_scores`` vectors are aligned and comparable.
"""

from mistralai.evaluations.optimization._rng import DeterministicRng
from mistralai.evaluations.optimization.types import Candidate

_EPS = 1e-9


def dominates(a: Candidate, b: Candidate) -> bool:
    """True if ``a`` is at least as good as ``b`` on every instance and strictly better on
    at least one. Falls back to aggregate when the vectors are not aligned.

    ``None`` marks an errored record: ``a`` cannot dominate ``b`` where ``a`` errored and ``b``
    scored, and ``a`` scoring where ``b`` errored counts as an advantage for ``a``. A child that
    errors on a hard record therefore cannot escape a seed it never beats.
    """
    if len(a.instance_scores) != len(b.instance_scores) or not a.instance_scores:
        return a.aggregate > b.aggregate
    strictly_better = False
    for x, y in zip(a.instance_scores, b.instance_scores, strict=True):
        if x is None:
            if y is not None:
                return False
            continue
        if y is None:
            strictly_better = True
            continue
        if not x >= y:  # not ``x < y``: an unordered (NaN) pair blocks domination, as before
            return False
        if x > y:
            strictly_better = True
    return strictly_better


def dominated_by_any(candidate: Candidate, archive: list[Candidate]) -> bool:
    """The Pareto gate: is ``candidate`` dominated by anything already in the archive?"""
    return any(dominates(c, candidate) for c in archive)


def update_frontier(frontier: list[Candidate], candidate: Candidate) -> list[Candidate]:
    """Insert ``candidate``, dropping anything it dominates; skip it if dominated."""
    kept = [c for c in frontier if not dominates(candidate, c)]
    if not any(dominates(c, candidate) for c in kept):
        kept.append(candidate)
    return kept


def select_parent(archive: list[Candidate], rng: DeterministicRng) -> Candidate:
    """Frequency-weighted parent selection (canonical GEPA).

    Each candidate's weight is how many D_pareto instances it (co-)wins; the parent is then
    sampled proportionally. This balances exploration (every non-dominated prompt can be
    chosen) with exploitation (prompts that top more instances are picked more often). Missing
    (``None``) entries are left out of each instance's column.
    """
    if len(archive) == 1:
        return archive[0]
    n = max((len(c.instance_scores) for c in archive), default=0)
    if n == 0:
        return archive[rng.randint(0, len(archive) - 1)]

    weights = [0.0] * len(archive)
    for j in range(n):
        column = [
            (i, score)
            for i, c in enumerate(archive)
            if j < len(c.instance_scores) and (score := c.instance_scores[j]) is not None
        ]
        if not column:
            continue
        best = max(score for _, score in column)
        winners = [i for i, score in column if score >= best - _EPS]
        for i in winners:
            weights[i] += 1.0 / len(winners)
    return archive[rng.choice_weighted(weights)]


def _gen_num(gen: str) -> int:
    return int(gen) if gen.isdigit() else 0


def select_winner(archive: list[Candidate]) -> Candidate:
    """The final pick from the archive: gate-passers first, then best mean on D_pareto, then fewer
    errored records, then prefer the more recently evolved candidate (PREFER_CHILD tie-break)."""
    return max(
        archive,
        key=lambda c: (c.passed_goals, round(c.aggregate, 9), -_errored_count(c), _gen_num(c.gen)),
    )


def _errored_count(candidate: Candidate) -> int:
    """How many of the candidate's records errored (``None`` in ``instance_scores``)."""
    return sum(1 for score in candidate.instance_scores if score is None)
