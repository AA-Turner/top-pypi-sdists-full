"""Exact board ranks: one moved task is written, never a whole column.

Unranked tasks get stable, distinct base-257 fractions from their identity.
Their reduced denominators are odd and greater than one. Saved ranks use
powers of two, so a future unranked task cannot collide with a saved position.
No float precision limit or periodic rewrite of neighbours is needed.
"""

from collections import Counter
from fractions import Fraction


def identity(task: dict) -> tuple[str, str]:
    return task["project"], task["slug"]


def initial_rank(task: dict) -> Fraction:
    raw = (task["project"] + "\0" + task["slug"]).encode("utf-8")
    numerator = 0
    for byte in raw:
        numerator = numerator * 257 + byte + 1
    return Fraction(numerator, 257 ** len(raw))


def board_ranks(tasks: list[dict]) -> dict[tuple[str, str], Fraction]:
    ranks = {}
    for task in tasks:
        try:
            rank = Fraction(str(task.get("kanban_rank", "")))
            if rank.denominator & (rank.denominator - 1):
                raise ValueError("Saved ranks must be dyadic")
        except (ValueError, ZeroDivisionError):
            rank = initial_rank(task)
        ranks[identity(task)] = rank
    counts = Counter(ranks.values())
    # Hand-copied/imported metadata may duplicate a rank. Restore deterministic
    # read ordering without rewriting either user's record.
    for task in tasks:
        if counts[ranks[identity(task)]] > 1:
            ranks[identity(task)] = initial_rank(task)
    return ranks


def between(left: Fraction | None, right: Fraction | None) -> Fraction:
    if left is None and right is None:
        return Fraction(0)
    if left is None:
        return Fraction(right.__floor__() - 1)
    if right is None:
        return Fraction(left.__ceil__() + 1)
    if left >= right:
        raise ValueError("Board order changed; refresh the board and try again")
    denominator = 1
    while True:
        candidate = Fraction((left * denominator).__floor__() + 1, denominator)
        if candidate < right:
            return candidate
        denominator *= 2
