"""Which provider listing is this instrument.

A book stores ``VOLV-B``. A price feed lists that share as ``VOLV-B.ST``.
Asking for the book's internal id (``ins_…``) is a guaranteed miss, and
asking for the bare symbol misses every venue that suffixes an exchange.
Picking among several listings is not this function's job: zero or many
matches return no symbol, so the caller reports them instead of valuing
the wrong security.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

__all__ = ["ListingChoice", "match_listings"]


@dataclass(frozen=True, slots=True)
class ListingChoice:
    """``symbol`` is set only when exactly one candidate qualifies."""

    symbol: str = ""
    matches: tuple[str, ...] = ()


def _norm(value: object) -> str:
    return str(value or "").strip().upper()


def match_listings(
    symbol: str,
    currency: str,
    candidates: Sequence[Mapping[str, Any]],
    *,
    exclude: str = "",
) -> ListingChoice:
    """The listings whose symbol is ``symbol`` or ``symbol`` plus ``.VENUE``.

    A stated currency that disagrees with the instrument's currency is not
    a match. A blank currency does not contradict. ``exclude`` drops the
    symbol that was just asked and missed, so a retry cannot select it again.
    """
    wanted = _norm(symbol)
    if not wanted:
        return ListingChoice()
    held = _norm(currency)
    skip = _norm(exclude)
    found: list[str] = []
    seen: set[str] = set()
    for row in candidates:
        raw = str(row.get("symbol") or "").strip()
        sym = _norm(raw)
        if not sym or sym == skip or sym in seen:
            continue
        if sym != wanted and not sym.startswith(wanted + "."):
            continue
        row_ccy = _norm(row.get("currency"))
        if held and row_ccy and row_ccy != held:
            continue
        seen.add(sym)
        found.append(raw)
    if len(found) == 1:
        return ListingChoice(symbol=found[0], matches=(found[0],))
    return ListingChoice(matches=tuple(found))
