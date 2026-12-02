"""As-of row selection with a staleness budget — pure, no I/O, no clock.

One implementation of the rule that governs every point-in-time lookup in the
Investor subsystem: *the newest row dated at or before the valuation date, within
an explicit staleness budget, or nothing.*

It exists as a shared primitive rather than as a copy in each store because of
the **no-lookahead** clause. Using a rate or price dated AFTER the valuation date
makes historical valuations and any future backtest wrong in a way nothing
downstream can detect — the number looks entirely ordinary. A second
implementation of that guard is a second chance to get it wrong, and the drift
would be invisible until someone reconciled a year-old statement by hand.

The wider lesson this encodes (``tasks/lessons.md``, 2026-08-01
``promoted-helper-default-wrong-in-new-domain``): two stores that resolve
"the value as of a date" must share the resolution, not merely resemble it.

Callers layer their own domain steps around this: ``infra/fx.py`` adds identity,
inversion and pivot triangulation; ``investor/prices.py`` uses it bare. What none
of them may do is re-implement the ordering or the budget.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Sequence

__all__ = ["AsOfPick", "as_of_sort_key", "pick_as_of", "to_date"]


def to_date(value: str) -> date | None:
    """Parse an ISO date or the date part of a timestamp. ``None`` if unparseable.

    Returns ``None`` rather than raising: a malformed date in ONE stored row must
    not take down a whole valuation. The row is skipped and the caller's
    staleness accounting simply never sees it.
    """
    text = (value or "").strip()
    if not text:
        return None
    try:
        return date.fromisoformat(text[:10])
    except ValueError:
        return None


def as_of_sort_key(
    day: str, source: str, source_priority: Sequence[str] = ()
) -> tuple:
    """Sort key ordering rows NEWEST first, then by declared source priority.

    Source order is part of the key so that two providers publishing the same
    date resolve deterministically. Without it, whichever row the database
    happened to return first would win, and the answer could change between two
    identical queries — which makes a valuation unreproducible.
    """
    d = to_date(day)
    rank = (
        list(source_priority).index(source)
        if source in tuple(source_priority)
        else len(tuple(source_priority))
    )
    # Negated components sort descending inside an ascending sort.
    if d is None:
        return (1, 0, 0, 0, rank, source)
    return (0, -d.year, -d.month, -d.day, rank, source)


@dataclass(frozen=True, slots=True)
class AsOfPick:
    row: Any
    staleness_days: int


def pick_as_of(
    rows: Sequence[Any],
    *,
    as_of: str,
    max_staleness_days: int,
    date_of,
    source_of=None,
    source_priority: Sequence[str] = (),
) -> AsOfPick | None:
    """The newest row at or before ``as_of``, within the budget. Or ``None``.

    ``date_of`` / ``source_of`` are accessors so this works over dicts, rows or
    dataclasses without the helper knowing any store's column names.

    Three rules, and all three are refusals:

    * **No lookahead.** A row dated after ``as_of`` is never eligible, whatever
      the budget. Tomorrow's price cannot value today.
    * **Budgeted staleness.** A row older than ``max_staleness_days`` is not
      served. The default at every call site is 0; a surface that can tolerate a
      weekend passes 3, and whatever comes back still reports its true age.
    * **No interpolation.** There is no value "between" two stored rows. A gap is
      a gap, and ``None`` is the honest answer.

    Returns the row plus its true age so the caller can stamp it. A caller that
    discards ``staleness_days`` and presents the value as current has defeated
    the entire point.
    """
    target = to_date(as_of)
    if target is None or not rows:
        return None
    budget = max(0, int(max_staleness_days))

    best: AsOfPick | None = None
    best_key: tuple | None = None
    for row in rows:
        day = to_date(date_of(row))
        if day is None:
            continue
        age = (target - day).days
        # age < 0 is a row dated AFTER the valuation date. Callers commonly
        # pre-filter in SQL too, but this is the authoritative guard: a caller
        # that passes unfiltered rows (or whose filter is widened later) still
        # cannot get a lookahead value. Directly covered by
        # tests/unit/infra/test_asof.py, which passes rows the caller has NOT
        # filtered — the fx suite alone cannot exercise it.
        if age < 0 or age > budget:
            continue
        source = source_of(row) if source_of else ""
        key = as_of_sort_key(date_of(row), source, source_priority)
        if best_key is None or key < best_key:
            best, best_key = AsOfPick(row=row, staleness_days=age), key
    return best
