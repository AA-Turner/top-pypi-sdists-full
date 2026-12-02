"""Plausibility bounds for a transaction date.

``date.fromisoformat`` accepts any year in ``1..9999``, so it calls
``0002-07-04`` a real calendar day — and every caller that treated "parses as
a date" as "is a date" stored one. That is not a hypothetical: a live receipt
was edited to year 2 through the UI's ``<input type="date">`` year spinner,
passed the route's ``date.fromisoformat`` check, was refiled under
``finance/transactions/0002-07/``, and then sorted below every real row in the
ledger while its own ``source_file`` still said ``library/2025-07/``.

The bound here is deliberately SEPARATE from the ``implausible_past_date``
audit flag in ``receipt-ingest``:

* ``implausible_past_date`` is a SOFT signal — a genuinely old receipt is
  legitimate, so the draft is stored, flagged, and re-read by a stronger model.
* This module is a HARD bound. A year outside the window is not an old receipt,
  it is a typo or a mis-read, and it must never reach the store — because once
  stored it corrupts sort order, period grouping, and the folder the record is
  filed under, all of which key off the date.

Pure functions, no I/O: the same definition serves the HTTP boundary (user
edits) and the extractor (model output) so the two cannot drift.
"""

from __future__ import annotations

from datetime import date


def _local_today() -> date:
    """Today in the USER's configured zone, not the OS's.

    ``date.today()`` reads the host clock's zone. A server in UTC serving a
    user in ``Europe/Stockholm`` disagrees about which day it is for an hour
    either side of midnight — and on New Year's Eve that shifts the whole
    plausible-year CEILING by a year, rejecting a legitimately future-dated
    invoice. Imported lazily so this module stays a leaf for its callers.
    """
    from agntspace.infra.timezone import now_local

    return now_local().date()


__all__ = [
    "MIN_TXN_YEAR",
    "FUTURE_YEAR_SLACK",
    "txn_date_problem",
    "describe_txn_date_problem",
    "is_plausible_txn_date",
]

# Floor for a personal-finance record. Below this a value is a typo or a
# mis-read year, never a receipt. Overridable per-vault via
# ``receipt-ingest/config/extraction.yaml: min_transaction_year``.
MIN_TXN_YEAR = 1900

# A receipt or invoice may legitimately carry a date in the NEXT calendar year
# (a future-dated invoice booked in December). Beyond that is a typo. Day-level
# future dating is handled separately by the ``future_date`` audit flag.
FUTURE_YEAR_SLACK = 1


def txn_date_problem(
    value: str,
    *,
    today: date | None = None,
    min_year: int = MIN_TXN_YEAR,
) -> str:
    """Return "" when ``value`` is a plausible transaction date.

    Otherwise a short, stable, machine-readable reason:

    * ``malformed``       — not a real calendar day in ``YYYY-MM-DD`` form
    * ``year_too_early``  — parses, but predates ``min_year``
    * ``year_too_late``   — parses, but is beyond next calendar year

    An EMPTY input is not a problem here and returns "". Whether a date is
    REQUIRED is a separate question, owned by the caller — the route's
    ``allow_empty`` and the extractor's ``unreadable_date`` flag each answer it
    differently, and folding the two together would make this function lie to
    one of them.
    """
    text = (value or "").strip()
    if not text:
        return ""
    try:
        parsed = date.fromisoformat(text)
    except ValueError:
        return "malformed"
    if parsed.year < min_year:
        return "year_too_early"
    ceiling = (today or _local_today()).year + FUTURE_YEAR_SLACK
    if parsed.year > ceiling:
        return "year_too_late"
    return ""


def describe_txn_date_problem(
    reason: str,
    value: str,
    *,
    today: date | None = None,
    min_year: int = MIN_TXN_YEAR,
) -> str:
    """One plain sentence naming what is wrong and what a good value looks like.

    Rule 26: a reason code is not an explanation. This is what the user reads,
    so it states the offending value and the accepted range rather than echoing
    the slug.
    """
    ceiling = (today or _local_today()).year + FUTURE_YEAR_SLACK
    if reason == "malformed":
        return (
            f"{value!r} is not a real calendar date — it must be YYYY-MM-DD, "
            f"and the day has to exist in that month."
        )
    if reason == "year_too_early":
        return (
            f"{value!r} has the year {value.strip()[:4]}, which is before "
            f"{min_year} — that is a mis-typed or mis-read year, not a receipt. "
            f"Use a year between {min_year} and {ceiling}."
        )
    if reason == "year_too_late":
        return (
            f"{value!r} is dated beyond {ceiling}, which is further ahead than "
            f"a future-dated invoice can plausibly run. Use a year between "
            f"{min_year} and {ceiling}."
        )
    return f"{value!r} is not a usable transaction date."


def is_plausible_txn_date(
    value: str,
    *,
    today: date | None = None,
    min_year: int = MIN_TXN_YEAR,
) -> bool:
    """``True`` when ``value`` is empty or a plausible transaction date."""
    return not txn_date_problem(value, today=today, min_year=min_year)
