"""Ontology API — the /ontology page's backend (2026-08-13).

One overview read (the shared ``build_ontology_overview`` aggregation, Rule 25)
plus the full edit loop over the vault's ``ontology.yaml``: predicates
(add / update / delete), entity-type descriptions + aliases, and inference
rules (add / delete). Every mutation funnels through ``memory.ontology_service``
— the same functions the ``update_ontology`` agent tool and the Rule-21
proposal approve path drive — so no surface can drift from another.

Contract: every mutation here is granted ``write_vault`` via
``ROUTE_CONTRACT_MAP`` and passes the SAME literal to the service
(``tests/arch/test_contract_action_grants.py`` pins the pairing).
"""

from __future__ import annotations

import asyncio
import logging

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from agntspace.memory.ontology_service import OntologyUpdateError

log = logging.getLogger(__name__)

router = APIRouter(prefix="/ontology", tags=["ontology"])

_CONTRACT_ACTION = "write_vault"

# Stable service error codes → HTTP status. Everything else is a 500.
_HTTP_STATUS = {  # arch:deterministic — HTTP mapping of the service's own error codes
    "not_found": 404,
    "duplicate": 409,
    "in_use": 409,
    "has_dependents": 409,
    "protected": 409,
    "alias_shadows_predicate": 409,
    "immutable_name": 400,
    "missing_name": 400,
    "missing_predicate": 400,
    "unknown_type": 400,
    "unknown_inverse": 400,
    "unknown_predicate": 400,
    "invalid_domain": 400,
    "invalid_range": 400,
    "invalid_cardinality": 400,
    "invalid_knowledge_type": 400,
    "invalid_aliases": 400,
    "vault_unavailable": 503,
    "ontology_missing": 503,
}


def _http_error(exc: OntologyUpdateError) -> HTTPException:
    """Structured detail so the UI can show the reason, not a status code
    (Rule 26): ``{"code": ..., "message": ...}``."""
    return HTTPException(
        status_code=_HTTP_STATUS.get(exc.code, 500),
        detail={"code": exc.code, "message": str(exc)},
    )


def signal_embedder(state):
    """The process's embedding model, for grouping gap signals. None when
    semantic search has none (grouping then goes by wording only)."""
    embeddings = getattr(state, "vault_embeddings", None)
    get_model = getattr(embeddings, "_get_model", None)
    if get_model is None:
        return None
    try:
        return get_model()
    except Exception:
        log.debug("embedding model unavailable for signal grouping", exc_info=True)
        return None


def _state(request: Request) -> tuple:
    state = request.app.state
    return (
        getattr(state, "vault", None),
        getattr(state, "writer", None),
        getattr(state, "automation_db", None),
        getattr(state, "knowledge_graph", None),
    )


class PredicateBody(BaseModel):
    """Add/update payload. ``domain``/``range``/``aliases`` accept a list or a
    comma-separated string — the service normalizes both."""

    name: str | None = None
    domain: list[str] | str | None = None
    range: list[str] | str | None = None
    inverse: str | None = None
    cardinality: str | None = None
    knowledge_type: str | None = None
    temporal: bool | None = None
    aliases: list[str] | str | None = None
    description: str | None = None


class EntityTypeBody(BaseModel):
    aliases: list[str] | None = None
    description: str | None = None


class InferenceRuleBody(BaseModel):
    name: str
    if_predicate: str
    then_predicate: str
    swap: bool = False


@router.get("/overview")
async def ontology_overview(request: Request) -> dict:
    """The whole ontology in one read: entity types, predicates, inference
    rules, gap signals, true usage counts.

    # arch:bounded-by-domain — the full ontology vocabulary (~100 predicates,
    # 17 types); never paginated, and `counts` carries the true totals.
    """
    from agntspace.memory.ontology_service import build_ontology_overview

    vault, _writer, automation_db, graph = _state(request)
    automation_db = getattr(request.app.state, "automation_db_read", None) or automation_db
    return await build_ontology_overview(
        vault=vault, graph=graph, automation_db=automation_db,
    )


@router.get("/usage")
async def ontology_usage(request: Request) -> dict:
    """The ontology as the graph uses it: every observed shape of fact
    (subject type, predicate, object type) with its true count and whether
    the ontology allows it.

    # arch:bounded-by-domain — one row per (type, predicate, type) the graph
    # holds, bounded by the vocabulary; never paginated, and `patterns_total`
    # + `triples_total` carry the true totals.
    """
    from agntspace.memory.ontology_service import build_ontology_usage

    return await build_ontology_usage(
        graph=getattr(request.app.state, "knowledge_graph", None),
        vault=getattr(request.app.state, "vault", None),
    )


@router.get("/pipeline")
async def ontology_pipeline(request: Request) -> dict:
    """Live status of each stage the ontology passes through: what is
    loaded, what the graph holds, pending gap signals, the detector's
    settings and the proposals awaiting a decision. Every block carries
    its own ``available`` flag."""
    from agntspace.memory.ontology_service import build_ontology_pipeline

    state = request.app.state
    return await build_ontology_pipeline(
        vault=getattr(state, "vault", None),
        graph=getattr(state, "knowledge_graph", None),
        automation_db=getattr(state, "automation_db_read", None)
        or getattr(state, "automation_db", None),
        detector=getattr(state, "ontology_gap_detector", None),
    )


@router.get("/health")
async def ontology_health(request: Request) -> dict:
    """How much of the graph the ontology describes (catch-all rate,
    typed-entity share, relation coverage) and which competency questions
    it can answer. Every rate comes with the counts it is made of."""
    from agntspace.memory.ontology_service import build_ontology_health, load_health_config

    state = request.app.state
    return await build_ontology_health(
        graph=getattr(state, "knowledge_graph", None),
        vault=getattr(state, "vault", None),
        config=load_health_config(getattr(state, "skills", None)),
    )


@router.get("/signals/groups")
async def ontology_signal_groups(request: Request) -> dict:
    """The pending gap signals grouped by meaning, each group with the
    existing predicate it looks like another name for. Suggests only."""
    from agntspace.memory.ontology_service import build_signal_groups

    state = request.app.state
    detector = getattr(state, "ontology_gap_detector", None)
    return await build_signal_groups(
        automation_db=getattr(state, "automation_db_read", None)
        or getattr(state, "automation_db", None),
        graph=getattr(state, "knowledge_graph", None),
        vault=getattr(state, "vault", None),
        config=getattr(detector, "grouping", None),
        embedder=signal_embedder(state),
    )


@router.post("/predicates")
async def add_predicate_route(request: Request, body: PredicateBody) -> dict:
    """Define a new predicate (also how a gap signal is adopted by hand)."""
    from agntspace.memory.ontology_service import add_predicate

    vault, writer, automation_db, graph = _state(request)
    try:
        return await add_predicate(
            vault=vault,
            writer=writer,
            predicate={k: v for k, v in body.model_dump().items() if v is not None},
            automation_db=automation_db,
            contract_action=_CONTRACT_ACTION,
            graph=graph,
        )
    except OntologyUpdateError as exc:
        raise _http_error(exc) from exc


@router.put("/predicates/{name}")
async def update_predicate_route(
    request: Request, name: str, body: PredicateBody,
) -> dict:
    """Update a predicate's definition (name itself is immutable)."""
    from agntspace.memory.ontology_service import update_predicate

    vault, writer, automation_db, graph = _state(request)
    # `exclude_unset` keeps the tri-state contract: an omitted field is left
    # untouched, an explicitly-null/empty field CLEARS back to its default.
    updates = body.model_dump(exclude_unset=True)
    try:
        return await update_predicate(
            vault=vault,
            writer=writer,
            name=name,
            updates=updates,
            automation_db=automation_db,
            contract_action=_CONTRACT_ACTION,
            graph=graph,
        )
    except OntologyUpdateError as exc:
        raise _http_error(exc) from exc


@router.delete("/predicates/{name}")
async def delete_predicate_route(request: Request, name: str) -> dict:
    """Delete an unused predicate. Refuses — with the true count — while any
    active triple still uses it, and refuses entirely when the graph isn't
    ready to answer (an unknown usage must never read as zero, Rule 20)."""
    from agntspace.memory.ontology_service import delete_predicate

    vault, writer, _db, graph = _state(request)
    if graph is None:
        raise HTTPException(
            status_code=503,
            detail={
                "code": "graph_not_ready",
                "message": "The knowledge graph is still loading, so predicate "
                "usage can't be verified yet — try again shortly.",
            },
        )
    counts = await asyncio.to_thread(graph.predicate_counts)
    try:
        return await delete_predicate(
            vault=vault,
            writer=writer,
            name=name,
            usage_count=int(counts.get(name, 0)),
            contract_action=_CONTRACT_ACTION,
        )
    except OntologyUpdateError as exc:
        raise _http_error(exc) from exc


@router.put("/entity-types/{type_id}")
async def update_entity_type_route(
    request: Request, type_id: str, body: EntityTypeBody,
) -> dict:
    """Edit an entity type's description/aliases. The type SET is engine-bound
    — adding a new type is development work, and the UI says so honestly."""
    from agntspace.memory.ontology_service import update_entity_type

    vault, writer, _db, _graph = _state(request)
    try:
        return await update_entity_type(
            vault=vault,
            writer=writer,
            type_id=type_id,
            updates=body.model_dump(exclude_unset=True),
            contract_action=_CONTRACT_ACTION,
        )
    except OntologyUpdateError as exc:
        raise _http_error(exc) from exc


@router.post("/inference-rules")
async def add_inference_rule_route(
    request: Request, body: InferenceRuleBody,
) -> dict:
    """Add an inference rule over two defined predicates."""
    from agntspace.memory.ontology_service import add_inference_rule

    vault, writer, _db, _graph = _state(request)
    try:
        return await add_inference_rule(
            vault=vault,
            writer=writer,
            rule=body.model_dump(),
            contract_action=_CONTRACT_ACTION,
        )
    except OntologyUpdateError as exc:
        raise _http_error(exc) from exc


@router.delete("/signals/{predicate}")
async def dismiss_signal_route(request: Request, predicate: str) -> dict:
    """Dismiss a gap signal — "not worth a predicate right now" (Rule 29:
    Define and Dismiss are the signal row's two standard verbs).

    Clears the accumulated count (durable rows + this process's un-flushed
    delta). NOT a permanent mute: if the extractor produces the predicate
    again, counts re-accumulate from zero and the signal re-surfaces —
    which is exactly the honest behavior for "junk today" that turns out
    to be a real pattern later.
    """
    from agntspace.memory import ontology as onto
    from agntspace.memory.ontology_fallbacks import (
        merged_fallback_report,
        resolve_predicates,
    )

    automation_db = getattr(request.app.state, "automation_db", None)
    current = await merged_fallback_report(automation_db, min_count=1)
    if not any(r.get("predicate") == predicate for r in current):
        raise HTTPException(
            status_code=404,
            detail={
                "code": "not_found",
                "message": f"No pending signal for '{predicate}'.",
            },
        )
    removed = 0
    if automation_db is not None:
        removed = await resolve_predicates(automation_db, [predicate])
    onto.discard_fallback(predicate)
    return {
        "dismissed": predicate,
        "removed_rows": removed,
        "message": f"Signal '{predicate}' dismissed — it will re-surface if "
                   f"the extractor produces it again.",
    }


@router.delete("/inference-rules/{name}")
async def delete_inference_rule_route(request: Request, name: str) -> dict:
    """Delete inference rule(s) by name."""
    from agntspace.memory.ontology_service import delete_inference_rule

    vault, writer, _db, _graph = _state(request)
    try:
        return await delete_inference_rule(
            vault=vault,
            writer=writer,
            name=name,
            contract_action=_CONTRACT_ACTION,
        )
    except OntologyUpdateError as exc:
        raise _http_error(exc) from exc
