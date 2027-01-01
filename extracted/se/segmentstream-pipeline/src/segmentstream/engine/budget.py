"""The byte budget of the service's large answers: a run's read, its logs and the lineage.

An answer is a core it always carries and pieces, mostly one per step, each with variants from
whole to slim: a step's whole view first, then the same view without its heaviest detail, one
kind at a time. The answer carries every piece whole while its JSON, as the service sends it,
stays within :data:`~segmentstream.engine.limits.READ_BUDGET_BYTES`; that is every ordinary
answer. When it would not, :func:`fit` slims pieces, those that are not kept longest from the
last to the first, then those that are; and if the slim pieces still do not fit, leaves out
whole pieces from the last. The answer then says it is incomplete. The same pieces always fit
the same way: nothing depends on a clock or on chance.
"""

from __future__ import annotations

import json
from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass


def json_size(value: object) -> int:
    """The bytes of ``value``'s JSON as the service sends it (compact, UTF-8)."""
    return len(
        json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode(
            "utf-8", "surrogatepass"
        )
    )


def member_size(key: str, value: object) -> int:
    """What one member of an object adds to the object's JSON, its comma included."""
    return json_size(key) + 1 + json_size(value) + 1


@dataclass(frozen=True, slots=True)
class Piece:
    """One part of an answer that the budget may slim or leave out.

    ``sizes`` are the bytes each variant adds to the answer, whole first and never growing, each
    with its separators; ``kept_longest`` pieces (a failed step's) are slimmed after the others.
    """

    sizes: tuple[int, ...]
    kept_longest: bool = False


def fit(core: int, pieces: Sequence[Piece], budget: int) -> tuple[list[int | None], bool]:
    """The variant each piece takes, ``None`` for a piece left out, and whether every piece is
    whole, for an answer whose core takes ``core`` bytes.

    The budget bounds only the pieces. When the core alone is over it, every piece is left out
    and the answer, still over its budget, says it is incomplete.
    """
    levels: list[int | None] = [0] * len(pieces)
    total = core + sum(piece.sizes[0] for piece in pieces)
    if total <= budget:
        return levels, True
    order = [
        *(index for index in reversed(range(len(pieces))) if not pieces[index].kept_longest),
        *(index for index in reversed(range(len(pieces))) if pieces[index].kept_longest),
    ]
    for index in order:
        sizes = pieces[index].sizes
        for level in range(1, len(sizes)):
            if total <= budget:
                return levels, False
            total -= sizes[level - 1] - sizes[level]
            levels[index] = level
    for index in reversed(range(len(pieces))):
        if total <= budget:
            break
        kept = levels[index]
        assert kept is not None
        total -= pieces[index].sizes[kept]
        levels[index] = None
    return levels, False


def keep_order(kept_longest: Sequence[bool]) -> list[int]:
    """The order in which :func:`fit` keeps pieces' detail longest: the pieces kept longest,
    then the others, each in their order; it slims them from the other end."""
    return [
        *(index for index, longest in enumerate(kept_longest) if longest),
        *(index for index, longest in enumerate(kept_longest) if not longest),
    ]


async def fit_kept_first(
    core: int,
    slim: Sequence[int],
    kept_longest: Sequence[bool],
    sizes: Callable[[int], Awaitable[tuple[int, ...]]],
    budget: int,
    *,
    depth: int,
) -> tuple[list[int | None], bool]:
    """What :func:`fit` answers, for pieces whose whole sizes are dear to learn (a log tail is
    read to be measured): it asks a piece's ``sizes`` only while the answer may keep any of its
    detail, in keep order, the pieces kept longest first and then the others, each in their
    order, and asks no more once a piece does not fit whole.

    ``slim`` is each piece's slimmest size, the last of the sizes ``sizes`` gives; every piece
    has ``depth + 1`` variants, its slimmest at ``depth``. :func:`fit` slims pieces from the
    other end, so the pieces before the first that does not fit whole stay whole, and those
    after it slim.
    """
    count = len(slim)
    total = core + sum(slim)
    if count == 0:
        return [], total <= budget
    keep = keep_order(kept_longest)
    levels: list[int | None] = [None] * count
    if total > budget:
        # Even every piece slim is over: all are slim, and pieces go from the last.
        levels = [depth] * count
        for index in reversed(range(count)):
            if total <= budget:
                break
            total -= slim[index]
            levels[index] = None
        return levels, False
    for position, index in enumerate(keep):
        options = await sizes(index)
        rest = total - options[-1]
        level = next(level for level, size in enumerate(options) if rest + size <= budget)
        levels[index] = level
        total = rest + options[level]
        if level:
            for later in keep[position + 1 :]:
                levels[later] = depth
            return levels, False
    return levels, True


def slimmed(
    view: Mapping[str, object], heavy: Sequence[str]
) -> tuple[tuple[int, ...], list[dict[str, object]]]:
    """A view's variants from whole to slim, each without one more of the ``heavy`` keys it has,
    with the bytes each adds to a list (its comma included)."""
    whole = dict(view)
    sizes = [json_size(whole) + 1]
    variants = [whole]
    current = whole
    for key in heavy:
        if key in current:
            sizes.append(sizes[-1] - member_size(key, current[key]))
            current = {name: value for name, value in current.items() if name != key}
        else:
            sizes.append(sizes[-1])
        variants.append(current)
    return tuple(sizes), variants


__all__ = [
    "Piece",
    "fit",
    "fit_kept_first",
    "json_size",
    "keep_order",
    "member_size",
    "slimmed",
]
