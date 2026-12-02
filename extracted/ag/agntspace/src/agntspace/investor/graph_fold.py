"""Investor → knowledge-graph fold. Reachability, never numbers.

Mirrors ``finance/graph_fold.py`` including its central discipline: **every
amount, quantity and price stays OUT of the graph.** The ledger is the sole
authority for figures (Rule 20), and a triple carrying "worth 1,284,300 SEK"
would be a second copy that goes stale the moment a price is recorded — stale,
undated, and indistinguishable from the live one when recalled.

What the graph carries is REACHABILITY, so *"what do I own in Nordic banks?"*
and *"what did I think about Volvo?"* resolve through ``query_knowledge``:

  * instruments as ``financial_instrument`` entities
  * issuers as ``organization``, linked ``issued_by``
  * accounts as ``organization`` (the institution), linked ``held_in_account``
  * **theses as entities carrying their prose**, linked ``thesis_about`` —
    the highest-value graph content in the subsystem, because it is the only
    part written in the user's own words and the only part no data provider
    could ever supply.

Benchmarks are deliberately skipped: an ``is_benchmark`` instrument is a
measuring stick, not a holding, and folding it would make "what do I own"
answer with OMXS30.
"""

from __future__ import annotations

import logging
from typing import Any

log = logging.getLogger(__name__)

__all__ = ["emit_instrument_facts", "emit_thesis_facts", "backfill_investor_graph"]

_ISSUED_BY = "issued_by"
_HELD_IN = "held_in_account"
_LISTED_ON = "listed_on"
_THESIS_ABOUT = "thesis_about"

# Structural sentinels, not a content vocabulary — the same shape as
# finance's placeholder guard. A node named after one of these becomes a
# meaningless star hub that every instrument points at.
_PLACEHOLDER = frozenset({  # arch:deterministic — import sentinels, not a taxonomy
    "", "unknown", "unspecified", "n/a", "na", "none", "null", "-",
})


def _is_placeholder(text: str) -> bool:
    return str(text or "").strip().lstrip("_").lower() in _PLACEHOLDER


def _instrument_label(instrument: Any) -> str:
    """Prefer the human name; fall back to the ticker, never to the id.

    An opaque `ins_69759a4efa1d` node is unreachable by any question a person
    would actually ask, which defeats the point of folding it at all.
    """
    for attr in ("name", "symbol", "isin"):
        value = str(getattr(instrument, attr, "") or "").strip()
        if value and not _is_placeholder(value):
            return value
    return ""


def emit_instrument_facts(
    graph: Any, instrument: Any, *, account: Any = None, save: bool = True
) -> int:
    """Fold ONE instrument (and optionally the account holding it).

    Returns the number of triples emitted; never raises — a graph problem must
    not break a ledger write.
    """
    if graph is None or instrument is None:
        return 0
    if getattr(instrument, "is_benchmark", False):
        # A measuring stick is not a holding.
        return 0
    label = _instrument_label(instrument)
    if not label:
        return 0

    emitted = 0
    try:
        subject = graph.registry.add(
            label, entity_type="financial_instrument", authority="system",
        )
    except Exception:
        log.debug("investor-fold: register failed for %s", label, exc_info=True)
        return 0
    if not subject:
        return 0

    # `issuer_slug`, not `issuer` — the real column name. Writing the fold
    # against an imagined field is how an edge silently never fires: getattr
    # returns "", the branch is skipped, and nothing anywhere reports it.
    issuer = str(getattr(instrument, "issuer_slug", "") or "").strip()
    if issuer and not _is_placeholder(issuer):
        emitted += _link(
            graph, subject, _ISSUED_BY, issuer, "organization",
            source=f"investor:instrument:{getattr(instrument, 'instrument_id', '')}",
        )

    # Where it trades. Makes "what do I hold on Nordic exchanges?" reachable.
    exchange = str(getattr(instrument, "exchange_mic", "") or "").strip()
    if exchange and not _is_placeholder(exchange):
        emitted += _link(
            graph, subject, _LISTED_ON, exchange, "organization",
            source=f"investor:instrument:{getattr(instrument, 'instrument_id', '')}",
        )

    institution = str(getattr(account, "institution", "") or "").strip()
    if institution and not _is_placeholder(institution):
        emitted += _link(
            graph, subject, _HELD_IN, institution, "organization",
            source=f"investor:account:{getattr(account, 'account_id', '')}",
        )

    if emitted and save:
        _save(graph)
    return emitted


def emit_thesis_facts(graph: Any, thesis: Any, instrument: Any, *, save: bool = True) -> int:
    """Fold ONE thesis and link it to what it is about.

    The thesis PROSE goes into the graph, because it is the one thing here a
    market-data provider could never supply and the one thing worth recalling
    in a later conversation. Numbers still stay out: a thesis entity carries
    the argument, and the ledger carries what it is currently worth.
    """
    if graph is None or thesis is None:
        return 0
    title = str(getattr(thesis, "title", "") or "").strip()
    label = _instrument_label(instrument) if instrument is not None else ""
    name = title or (f"Thesis on {label}" if label else "")
    if not name:
        return 0
    try:
        subject = graph.registry.add(name, entity_type="thesis", authority="system")
    except Exception:
        log.debug("investor-fold: thesis register failed", exc_info=True)
        return 0
    if not subject or not label:
        return 0
    emitted = _link(
        graph, subject, _THESIS_ABOUT, label, "financial_instrument",
        source=f"investor:thesis:{getattr(thesis, 'thesis_id', '')}",
        source_date=str(getattr(thesis, "opened_date", "") or ""),
    )
    if emitted and save:
        _save(graph)
    return emitted


def _link(
    graph: Any,
    subject: str,
    predicate: str,
    object_name: str,
    object_type: str,
    *,
    source: str = "",
    source_date: str = "",
) -> int:
    try:
        obj = graph.registry.add(
            object_name, entity_type=object_type, authority="system",
        )
        if not obj:
            return 0
        triple_id = graph.add_triple(
            subject=subject, predicate=predicate, obj=obj,
            authority="system", source_file=source, source_date=source_date,
            confidence=0.9, object_type=object_type,
            epistemic_status="believed",
        )
        # The graph answers -1 when it refuses a fact (an instrument and its
        # issuer resolving to one entity, say). A refused fact was counted as
        # emitted until 2026-11-10.
        return 0 if isinstance(triple_id, int) and triple_id < 0 else 1
    except Exception:
        log.debug(
            "investor-fold: triple failed %s -%s-> %s", subject, predicate, object_name,
            exc_info=True,
        )
        return 0


def _save(graph: Any) -> None:
    try:
        # trust_reason: committing state the caller already decided to change
        # is internal bookkeeping, not a user decision at the persistence site.
        graph.save()
    except Exception:
        log.debug("investor-fold: graph.save failed", exc_info=True)


async def backfill_investor_graph(ledger: Any, graph: Any, theses: Any = None) -> dict:
    """One-shot sweep over the security master and the journal.

    Idempotent — the registry dedups by name and ``add_triple`` upserts — so it
    is safe to re-run. Returns TRUE counts of what it walked and emitted
    (Rule 20), never the page size of anything.
    """
    if ledger is None or graph is None:
        return {"instruments": 0, "theses": 0, "triples": 0}

    accounts = {}
    try:
        for account in await ledger.list_accounts(include_closed=True):
            accounts[account.account_id] = account
    except Exception:
        log.debug("investor-fold: account listing failed", exc_info=True)

    triples = instruments_seen = 0
    offset = 0
    while True:
        page = await ledger.list_instruments(limit=200, offset=offset)
        rows = page.get("items") or []
        if not rows:
            break
        for instrument in rows:
            instruments_seen += 1
            triples += emit_instrument_facts(graph, instrument, save=False)
        if not page.get("has_more"):
            break
        offset += len(rows)

    theses_seen = 0
    if theses is not None:
        try:
            page = await theses.list_theses(limit=500)
            for thesis in page.get("items") or []:
                theses_seen += 1
                instrument = None
                try:
                    instrument = await ledger.get_instrument(thesis.instrument_id)
                except Exception:
                    log.debug("investor-fold: instrument lookup failed", exc_info=True)
                triples += emit_thesis_facts(graph, thesis, instrument, save=False)
        except Exception:
            log.debug("investor-fold: thesis listing failed", exc_info=True)

    if triples:
        _save(graph)
    return {
        "instruments": instruments_seen,
        "theses": theses_seen,
        "triples": triples,
    }
