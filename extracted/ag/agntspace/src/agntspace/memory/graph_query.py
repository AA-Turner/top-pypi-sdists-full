"""Typed questions to the knowledge graph: one dispatch for every surface.

The ``query_memory_graph`` agent tool, ``GET /api/graph/query`` and
``agntspace graph`` all answer a typed question through :func:`typed_query`,
so the agent, the page and the command line cannot give different answers to
the same question (Rule 25).

Three shapes of question, chosen by what is asked for:

* ``chain`` + ``entity``: follow relationships step by step
  (:meth:`KnowledgeGraph.follow_chain`).
* ``entity``: that entity's facts, filtered by relationship and by the type
  of the other end (:meth:`KnowledgeGraph.query_entity`).
* no ``entity``: facts across the whole graph by relationship and by the
  types at either end (:meth:`KnowledgeGraph.find_facts`).
"""

from __future__ import annotations

from typing import Any


def _names(value: Any) -> list[str]:
    """A filter value as a list of names: a list, or one comma-separated string."""
    if value is None:
        return []
    if isinstance(value, str):
        return [part.strip() for part in value.split(",") if part.strip()]
    if isinstance(value, list | tuple | set | frozenset):
        return [str(part).strip() for part in value if str(part).strip()]
    return [str(value).strip()] if str(value).strip() else []


def is_typed(params: dict) -> bool:
    """Whether ``params`` asks a typed question (any ontology filter set)."""
    return any(_names(params.get(key)) for key in ("predicates", "entity_types", "subject_types", "object_types", "chain"))


def _whole_number(value: Any, default: int, low: int, high: int) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        return default
    return max(low, min(high, number))


def typed_query(graph, params: dict, *, exclude_gated: bool = False) -> dict:
    """Answer one typed question. Synchronous: callers offload it.

    ``params`` keys: ``entity``, ``predicates``, ``entity_types``,
    ``include_inverse`` (default true), ``chain``, ``subject_types``,
    ``object_types``, ``depth``, ``limit``, ``offset``.

    Every answer carries ``found`` and ``mode`` (``chain`` | ``entity`` |
    ``facts``). A name the ontology does not know is reported in the
    answer's ``filters`` / ``unknown_predicates``, never silently ignored.

    ``exclude_gated``: leave out facts read from a gated folder and count
    them in ``gated_excluded``. The agent tool passes True when its answer
    goes to a cloud model; the local page and CLI do not.
    """
    entity = str(params.get("entity") or "").strip()
    predicates = _names(params.get("predicates"))
    entity_types = _names(params.get("entity_types"))
    chain = _names(params.get("chain"))
    include_inverse = params.get("include_inverse")
    include_inverse = True if include_inverse is None else bool(include_inverse)
    limit = _whole_number(params.get("limit"), 50, 1, 200)
    offset = _whole_number(params.get("offset"), 0, 0, 10**9)

    def not_found() -> dict:
        answer: dict = {"found": False, "mode": "entity", "message": f"Entity '{entity}' not found in the knowledge graph."}
        try:
            matches = graph.search_entities_ungated(entity) if exclude_gated else graph.search_entities(entity)
        except Exception:
            matches = []
        if matches:
            answer["message"] = f"Entity '{entity}' not found exactly, but similar entities exist."
            answer["suggestions"] = matches[:5]
        return answer

    if chain:
        if not entity:
            return {"found": False, "mode": "chain", "error": "no_entity", "message": "A chain needs an entity to start from."}
        result = graph.follow_chain(entity, chain, limit=limit, exclude_gated=exclude_gated)
        if result is None:
            return {**not_found(), "mode": "chain"}
        return {"found": bool(result.get("total")), "mode": "chain", **result}

    if entity:
        result = graph.query_entity(
            entity,
            depth=_whole_number(params.get("depth"), 1, 1, 4),
            predicates=predicates,
            entity_types=entity_types or _names(params.get("object_types")),
            include_inverse=include_inverse,
            exclude_gated=exclude_gated,
        )
        if result is None:
            return not_found()
        # The unfiltered neighbourhood is not part of a typed answer.
        result.pop("connected", None)
        matched = sum(len(rows) for rows in result["facts"].values()) + sum(len(rows) for rows in result["referenced_by"].values())
        return {"found": True, "mode": "entity", "matched": matched, **result}

    result = graph.find_facts(
        predicates=predicates,
        subject_types=_names(params.get("subject_types")),
        object_types=_names(params.get("object_types")) or entity_types,
        limit=limit,
        offset=offset,
        exclude_gated=exclude_gated,
    )
    return {"found": bool(result.get("total")), "mode": "facts", **result}
