"""fit whole results and row windows under a token budget, and say the budget that would have fit."""

from __future__ import annotations
import json
from collections.abc import Callable
from functools import partial
from typing import Any
from ....foundation.token_budget.token_budget import BYTES_PER_TOKEN as _BYTES_PER_TOKEN
from ....foundation.token_budget.token_budget import MAX_TOKENS as _MAX_TOKEN_BUDGET
from ....foundation.token_budget.token_budget import Budget, count_tokens, serialize
from ....shared.reads.search_contract import (
    EnvelopeState,
    MissingMarker)


# -- research_get: token budget, cursor, and the view table --------------------

# ~4 chars per token of JSON. Approximate on purpose: this only has to BOUND a
# payload, and a real tokenizer would drag a model dependency into a read path
# without making the bound any safer.
_CHARS_PER_TOKEN = 4


# `limit` at 200; the token budget trims below this anyway.


def _tokens(value: Any) -> int:
    return max(1, len(json.dumps(value, default=str)) // _CHARS_PER_TOKEN)


#: A `more_results` name is one line; an opening message or a page title can be a paragraph.
_ROW_NAME_CHARS = 100


def make_result_row(hit: dict) -> dict:
    """A hit with no card on the page, as one `more_results` line: what it is, how to open it, where a chat's match
    starts and whether only a command matched."""
    card = hit.get("card") or {}
    name = " ".join(str(hit.get("name") or card.get("name") or card.get("title") or "").split())
    if len(name) > _ROW_NAME_CHARS:
        name = name[: _ROW_NAME_CHARS - 1].rstrip() + "…"
    row = {
        "entity_type": hit.get("entity_type"),
        "id": hit.get("id") or card.get("doc_id"),
        "name": name,
        "line": card.get("line"),
        "matched": card.get("matched"),
    }
    return {key: value for key, value in row.items() if value not in (None, "")}


#: Of the budget, for the `beside` lines of a page that has no room for everything.
_BESIDE_SHARE = 4


def _fit_whole_results(
    results: list[dict],
    build: Callable[..., dict],
    budget: Budget,
    *,
    max_cards: int | None = None,
    measure: Callable[..., dict] | None = None,
    should_list_rest: bool = True,
    beside: list[dict] | None = None,
) -> dict:
    """As many WHOLE result cards as the budget holds, then a line each for the others while there is room, and an honest note.

    `build(cards, note, more)` is the page; `more` holds a `make_result_row` line for each of `results` whose card
    did not fit or is past `max_cards` (none unless `should_list_rest`). `measure` builds the page as it goes out on
    the wire (a delivery cursor in place of the native one), when that differs from what `build` returns; every size
    check uses it.

    `beside` are lines about something else (the chats a filter left out), given to both as `beside=`. A page with no
    room for everything gives them at most a quarter of it, and none that the first card needs. The budget it names
    holds them all.

    A card is a fixed shape: title, preview, ids, url, provenance. It is never
    shrunk to make one more fit and never cut in half, so the only thing that
    bends is how many arrive.

    The cards are paid for first and the lines get the room left: a reader judges a hit by its card, and a page of 3
    cards and 12 names hid the answer that ranked fourth (2026-12-31). `results_available` counts the ones not named.

    Measured against the COMPLETE envelope, not the rows: completeness markers,
    the query echo and the budget note all cost tokens, and a fit computed on
    rows alone is a fit that overflows once the envelope is wrapped around it.
    Measured with the real tokenizer, too -- the chars/4 estimate used elsewhere
    in this file over-counts ids and repeated structure, and a response cut by a
    bad guess looks exactly like one cut by a real limit.
    """
    total = len(results)
    max_cards = total if max_cards is None else min(total, max_cards)
    measure = measure or build
    found = {"results_available": total}

    if beside is not None:
        build, measure_beside = partial(build, beside=beside), measure
        measure = partial(measure_beside, beside=beside)

    rows = [make_result_row(hit) for hit in results] if should_list_rest else []
    # A page cut at `max_cards` carries the hint below itself: measured with one, so a retry at that budget holds it too.
    hint = {"fits_all_at_token_budget": _MAX_TOKEN_BUDGET} if max_cards < total else {}
    whole = measure(results[:max_cards], {**found, **hint} if results else None, rows[max_cards:])
    # All of them first: the last card takes the lines and the cursor off the page, so it can fit where one fewer does not.
    if max_cards == total and budget.fits(whole):
        return build(results, found if results else None, [])
    # Cut. Name the budget that would carry every card a page may hold, with its lines,
    # so the caller has a number to act on rather than a wall to hit again.
    note = {**found, "fits_all_at_token_budget": _budget_for(whole)}
    if beside and not budget.fits(whole):
        share = budget.token_budget - budget.token_budget // _BESIDE_SHARE

        def has_room(count: int) -> bool:
            lines = beside[:count]
            return (not results or budget.fits({"beside": lines}, reserve=share)) and budget.fits(
                measure_beside(results[:1], note, [], beside=lines)
            )

        kept_beside = beside[: _largest(len(beside), has_room)]
        build, measure = partial(build, beside=kept_beside), partial(measure_beside, beside=kept_beside)
        # With none of them kept, every card that fits still goes out, the hint left off when only it stands in the way.
        if not kept_beside and results and max_cards == total and budget.fits(measure(results, found, [])):
            return build(results, note if budget.fits(measure(results, note, [])) else found, [])
    if not results:
        return build(results, None, [])

    def fits(cards: int, listed: int) -> bool:
        return budget.fits(measure(results[:cards], note, rows[cards : cards + listed]))

    kept = _largest(max_cards, lambda cards: fits(cards, 0))
    if kept:
        listed = _largest(len(rows[kept:]), lambda count: fits(kept, count))
        return build(results[:kept], note, rows[kept : kept + listed])

    # Not even one card fits. Nothing is truncated to pretend otherwise.
    needed = _budget_cost(measure(results[:1], note, []))
    refusal = {
        **found,
        "first_result_tokens": needed,
        **({"min_token_budget": needed} if needed <= _MAX_TOKEN_BUDGET else {"read_instead": "entity"}),
    }
    listed = _largest(total, lambda count: budget.fits(_refuse(measure([], refusal, rows[:count]))))
    return _refuse(build([], refusal, rows[:listed]))


def _refuse(page: dict) -> dict:
    """`page` marked as one no card fits. The compact envelope omits a complete `completeness`; a refusal never is one."""
    missing = (page.get("completeness") or {}).get("missing", [])
    page["completeness"] = {
        "state": EnvelopeState.PARTIAL,
        "missing": sorted({*missing, MissingMarker.FIRST_RESULT_EXCEEDS_BUDGET}),
    }
    return page


def _budget_cost(payload: dict) -> int:
    """The smallest `token_budget` that admits this payload.

    A budget is TWO limits -- tokens, and `BYTES_PER_TOKEN` times as many bytes
    -- and either can bind. Text that tokenizes efficiently (ids, repeated
    structure, long runs of one character) hits the byte wall first, so a hint
    computed from tokens alone would name a budget that still refuses the
    payload. Answering with a number that does not work is worse than not
    answering.
    """
    text = serialize(payload)
    by_tokens = count_tokens(text)
    by_bytes = -(-len(text.encode("utf-8")) // _BYTES_PER_TOKEN)
    return max(by_tokens, by_bytes)


def _budget_for(page: dict) -> int:
    """The token budget at which `page` would have fitted.

    Rounded UP to the next hundred: a caller passing back the exact measurement
    would sit one token from the edge, and the next search's results are not the
    same size as this one's.
    """
    return min(_MAX_TOKEN_BUDGET, -(-_budget_cost(page) // 100) * 100)


def _largest(high: int, ok: Callable[[int], bool]) -> int:
    """The largest n in 1..high for which `ok(n)`, by binary search; 0 if none.
    Only an n that passed is returned, so the caller keeps nothing unmeasured."""
    low, kept = 1, 0
    while low <= high:
        mid = (low + high) // 2
        if ok(mid):
            kept, low = mid, mid + 1
        else:
            high = mid - 1
    return kept


def _fit(rows: list, budget: int) -> list:
    """Select a source-page row window using a cheap size estimate.

    Always select the first row so no item becomes unreachable. The MCP
    continuation layer fragments oversized source pages and enforces the exact
    whole-response limit after every envelope and cursor is included. Direct
    service callers retain the legacy approximate selection behavior.
    """
    out: list = []
    spent = 0
    for row in rows:
        cost = _tokens(row)
        if out and spent + cost > budget:
            break
        out.append(row)
        spent += cost
    return out


def _fit_sections(sections: list[tuple[str, list]], budget: int) -> tuple[dict[str, list], bool]:
    """Spend one budget across several lists in priority order.

    research_context has no cursor, so unlike _fit there is no always-emit-one
    floor — nothing is paginating and a forced row would just blow the budget.
    Dropping rows silently is the failure to avoid, hence the `truncated` flag."""
    kept: dict[str, list] = {}
    is_truncated = False
    spent = 0
    for key, rows in sections:
        taken: list = []
        for row in rows:
            cost = _tokens(row)
            if spent + cost > budget:
                break
            taken.append(row)
            spent += cost
        is_truncated = is_truncated or len(taken) < len(rows)
        kept[key] = taken
    return kept, is_truncated
