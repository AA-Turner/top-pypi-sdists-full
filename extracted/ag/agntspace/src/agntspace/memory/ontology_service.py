"""Adding a predicate to the ontology — the ONE implementation (2026-07-25).

Rule 21 slice 2. The `update_ontology(add_predicate)` agent tool already knew
how to edit `ontology.yaml`, but that logic lived inline in the tool handler,
so the proposal-approve path had nowhere to call. Two copies of "insert a
predicate before `related_to`, write, reload" is exactly the drift Rule 25's
shared-path rule exists to prevent: the number the agent quotes and the state
the approve button produces must come from one place.

So the mutation lives here and both callers drive it.

**One behaviour is new rather than moved.** The tool never cleared the durable
fallback row for the predicate it had just adopted. `reload_ontology` clears
the *in-memory* counter, which looked like enough while the counter WAS the
signal — but slice 1 made the signal durable and cross-process, and nothing
taught the table about adoption. A detector reading that table would have kept
re-proposing a predicate the ontology already defines, forever. `resolve_predicates`
closes that loop, and it is called here so neither caller can forget it.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)

ONTOLOGY_YAML_PATH = "system/skills/_meta/ontology/config/ontology.yaml"

# Fields a predicate definition may carry into ontology.yaml. Anything else in
# the caller's dict is dropped rather than written: an LLM-supplied or
# payload-supplied key must not become a schema field nobody defined.
_PREDICATE_FIELDS = (  # arch:deterministic — the ontology schema's own vocabulary
    "domain",
    "range",
    "inverse",
    "cardinality",
    "knowledge_type",
    "temporal",
    "aliases",
    "description",
)

# Fields an entity-type entry may carry besides its immutable `id` + `group`.
# The TYPE SET itself is engine-bound (the EntityType enum) — a new type is a
# code change, honestly surfaced as such (Rule 26 `code` remedy), never a YAML
# write that the loader would silently degrade to `thing`.
_ENTITY_TYPE_FIELDS = (  # arch:deterministic — the ontology schema's own vocabulary
    "aliases",
    "description",
)

# The catch-all must stay LAST — validate_triple falls through to it, so a
# predicate inserted after it is unreachable.
_CATCH_ALL = "related_to"  # arch:deterministic — ontology fall-through predicate


# How many pending gap signals the overview LISTS (most frequent first). The
# count beside them is always every signal.
SIGNALS_LISTED = 100  # arch:deterministic — a display page size, not a decision threshold


class OntologyUpdateError(RuntimeError):
    """Raised with a stable ``code`` so callers can map to HTTP/tool errors."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def _split_tokens(value: Any) -> list[str]:
    """Coerce a domain/range/aliases payload to a clean lowercase token list.

    Callers send strings ("Person", "person, organization") as readily as
    lists — the proposal approve card's richer-definition fields are free
    text. Before 2026-08-13 a bare string was written to the YAML verbatim,
    where the loader iterated it CHARACTER by character and silently degraded
    the predicate to ``any`` — data the writer accepted but no reader could
    use. Normalizing at the boundary fixes both callers at once.
    """
    if value is None:
        return []
    if isinstance(value, str):
        parts = value.split(",")
    elif isinstance(value, list | tuple | set | frozenset):
        parts = [str(v) for v in value]
    else:
        parts = [str(value)]
    return [p.strip().lower() for p in parts if p and p.strip()]


def build_predicate_entry(pred: dict) -> dict[str, Any]:
    """Normalize a predicate definition to what ontology.yaml accepts.

    ``name`` first so the emitted YAML reads like its neighbours; optional
    fields follow in schema order, and only if non-empty.
    """
    name = str(pred.get("name") or "").strip()
    if not name:
        raise OntologyUpdateError("missing_name", "Predicate requires a 'name'")
    entry: dict[str, Any] = {"name": name}
    for field in _PREDICATE_FIELDS:
        value = pred.get(field)
        if field in ("domain", "range", "aliases"):
            value = _split_tokens(value)
        if value:
            entry[field] = value
    return entry


def _read_ontology_yaml(vault) -> dict:
    """Read + parse the vault ontology YAML. The ONE read every mutation uses."""
    import yaml

    if vault is None:
        raise OntologyUpdateError("vault_unavailable", "Vault not available")
    if not vault.exists(ONTOLOGY_YAML_PATH):
        raise OntologyUpdateError(
            "ontology_missing", f"Ontology YAML not found at {ONTOLOGY_YAML_PATH}",
        )
    try:
        raw = vault._resolve(ONTOLOGY_YAML_PATH).read_text(encoding="utf-8")  # noqa: SLF001
        data = yaml.safe_load(raw) or {}
    except Exception as exc:
        raise OntologyUpdateError(
            "read_failed", f"Failed to read ontology YAML: {exc}",
        ) from exc
    if not isinstance(data, dict):
        raise OntologyUpdateError("read_failed", "Ontology YAML root must be a mapping")
    return data


async def _write_ontology_yaml(
    data: dict,
    *,
    vault,
    writer,
    contract_action: str | None = None,
    trust_reason: str | None = None,
) -> dict:
    """Dump + write the YAML, then hot-reload. Returns the reload status.

    Every mutation funnels through here so the write path (and the reload
    that makes the change live without a restart) cannot drift per caller.
    """
    import yaml

    if vault is None or writer is None:
        raise OntologyUpdateError("vault_unavailable", "Vault not available")
    try:
        content = yaml.dump(
            data, default_flow_style=False, allow_unicode=True, sort_keys=False,
        )
        await writer.awrite(
            ONTOLOGY_YAML_PATH,
            content,
            contract_action=contract_action,
            trust_reason=trust_reason,
        )
    except Exception as exc:
        raise OntologyUpdateError(
            "write_failed", f"Failed to write ontology YAML: {exc}",
        ) from exc

    from agntspace.memory.ontology import reload_ontology, vault_skills_dir

    # Reloads THIS process now. The worker and the scheduler notice the
    # changed file themselves (ontology.refresh_if_changed).
    skills_dir = vault_skills_dir(vault)
    return reload_ontology(str(skills_dir)) if skills_dir else {}


def _known_type_tokens() -> set[str]:
    """Every token a predicate's domain/range may legally name."""
    from agntspace.memory.ontology import ENTITY_GROUPS, LEGACY_TYPE_MAP, EntityType

    return (
        {t.value for t in EntityType}
        | set(ENTITY_GROUPS)
        | set(LEGACY_TYPE_MAP)
    )


def _validate_predicate_fields(
    updates: dict, predicates: list[dict], *, name: str,
) -> None:
    """Refuse malformed field values BEFORE they reach the YAML.

    The loader tolerates unknown tokens by silently widening to ``any`` —
    fine for hand edits, wrong for an API that can say no with a reason
    (Rule 26). Raises :class:`OntologyUpdateError` with a stable code.
    """
    known = _known_type_tokens()
    for axis in ("domain", "range"):
        values = updates.get(axis)
        if not values:
            continue
        if not isinstance(values, list):
            raise OntologyUpdateError(
                "invalid_" + axis, f"'{axis}' must be a list of entity types or groups",
            )
        bad = [str(v) for v in values if str(v).lower() not in known]
        if bad:
            raise OntologyUpdateError(
                "unknown_type",
                f"Unknown entity type(s) in {axis}: {', '.join(bad)}. "
                f"Use entity type ids or group names (agent, abstract, artifact, "
                f"possession, place, any).",
            )

    cardinality = updates.get("cardinality")
    if cardinality and cardinality not in ("one", "many"):
        raise OntologyUpdateError(
            "invalid_cardinality", "cardinality must be 'one' or 'many'",
        )

    knowledge_type = updates.get("knowledge_type")
    if knowledge_type:
        from agntspace.memory.ontology import KnowledgeType

        valid_kts = {kt.value for kt in KnowledgeType}
        if knowledge_type not in valid_kts:
            raise OntologyUpdateError(
                "invalid_knowledge_type",
                f"knowledge_type must be one of: {', '.join(sorted(valid_kts))}",
            )

    inverse = updates.get("inverse")
    if inverse:
        defined = {str(p.get("name")) for p in predicates}
        if inverse not in defined and inverse != name:
            raise OntologyUpdateError(
                "unknown_inverse",
                f"Inverse predicate '{inverse}' is not defined in the ontology",
            )

    aliases = updates.get("aliases")
    if aliases:
        if not isinstance(aliases, list):
            raise OntologyUpdateError("invalid_aliases", "'aliases' must be a list")
        defined = {str(p.get("name")) for p in predicates if p.get("name") != name}
        shadowing = [str(a) for a in aliases if str(a) in defined]
        if shadowing:
            # The loader would silently drop these (a real name always wins
            # over an alias) — refusing up front beats a no-op the user has
            # to discover.
            raise OntologyUpdateError(
                "alias_shadows_predicate",
                f"Alias(es) {', '.join(shadowing)} shadow existing predicate "
                f"names — an alias must not collide with a real predicate.",
            )


async def add_predicate(
    *,
    vault,
    writer,
    predicate: dict,
    automation_db=None,
    contract_action: str | None = None,
    trust_reason: str | None = None,
    graph=None,
) -> dict:
    """Add one predicate to ontology.yaml, reload, and close the gap signal.

    Returns ``{added, reload, resolved_fallbacks, message}``.
    Raises :class:`OntologyUpdateError` — callers map ``code`` to their own
    error surface rather than parsing a message string.

    ``automation_db`` is optional so the tool path (which may run without a
    DB handle) still works; when present, the adopted predicate's durable
    fallback row is deleted so the detector stops proposing it.
    """
    if vault is None or writer is None:
        raise OntologyUpdateError("vault_unavailable", "Vault not available")

    entry = build_predicate_entry(predicate)
    name = entry["name"]

    data = _read_ontology_yaml(vault)
    predicates = list(data.get("predicates") or [])
    if any(str(p.get("name")) == name for p in predicates):
        raise OntologyUpdateError(
            "duplicate", f"Predicate '{name}' already exists",
        )
    _validate_predicate_fields(entry, predicates, name=name)

    insert_idx = len(predicates)
    for i, p in enumerate(predicates):
        if p.get("name") == _CATCH_ALL:
            insert_idx = i
            break
    predicates.insert(insert_idx, entry)
    data["predicates"] = predicates

    reload_result = await _write_ontology_yaml(
        data,
        vault=vault,
        writer=writer,
        contract_action=contract_action,
        trust_reason=trust_reason,
    )

    # The predicate — and every ALIAS it declares — is now expressible, so
    # their fallback rows are no longer gaps. Aliases matter as much as the
    # name (2026-08-13): validate_triple resolves an alias BEFORE the lookup,
    # so future occurrences never count as fallbacks — but the accumulated
    # rows would sit in the Signals tab forever, and the gap detector (which
    # checks defined NAMES, not aliases) would keep proposing them.
    resolved = 0
    if automation_db is not None:
        from agntspace.memory.ontology_fallbacks import resolve_predicates

        covered = [name, *[str(a) for a in (entry.get("aliases") or [])]]
        resolved = await resolve_predicates(automation_db, covered)

    retyped = _retype_adopted(graph)
    return {
        "added": name,
        "reload": reload_result,
        "resolved_fallbacks": resolved,
        "retyped_facts": retyped,
        "message": f"Predicate '{name}' added to ontology and reloaded." + _retyped_note(retyped),
    }


def _retype_adopted(graph) -> int:
    """After a predicate is defined or gains another name: the facts THIS
    process holds that were written with that name, and stored as the
    catch-all because it did not exist, get it back. Returns how many.

    Facts written by the worker or the scheduler since this process started
    are not in its memory; the graph owner re-types those at its next start.
    Never raises: the predicate is defined either way."""
    if graph is None or not hasattr(graph, "retype_fallback_triples"):
        return 0
    try:
        return int(graph.retype_fallback_triples().get("retyped", 0))
    except Exception:
        log.warning("re-typing catch-all facts after an ontology change failed", exc_info=True)
        return 0


def _retyped_note(retyped: int) -> str:
    if not retyped:
        return ""
    return (
        f" {retyped} stored fact{'s' if retyped != 1 else ''} written with it "
        f"{'were' if retyped != 1 else 'was'} re-typed from related_to."
    )


async def update_predicate(
    *,
    vault,
    writer,
    name: str,
    updates: dict,
    automation_db=None,
    contract_action: str | None = None,
    trust_reason: str | None = None,
    graph=None,
) -> dict:
    """Update fields on an existing predicate. The name itself is immutable —
    stored triples reference predicates by name, so a rename would silently
    orphan every edge using the old one (delete + re-add is the honest path,
    and delete is usage-guarded).

    ``updates`` may carry any of :data:`_PREDICATE_FIELDS`; a key present
    with a falsy value CLEARS that field (back to its default), a key absent
    leaves it untouched.

    When ``automation_db`` is present and the update adds ALIASES, their
    durable fallback rows are resolved — an aliased name is now expressible
    (validate_triple maps it to this predicate), so its gap signal is closed
    exactly like an adopted name's. This is the mechanism that lets a signal
    like ``bought_at`` be absorbed into ``shopped_at`` instead of forcing a
    near-duplicate predicate into the vocabulary.
    """
    data = _read_ontology_yaml(vault)
    predicates = list(data.get("predicates") or [])

    entry = next((p for p in predicates if str(p.get("name")) == name), None)
    if entry is None:
        raise OntologyUpdateError("not_found", f"Predicate '{name}' is not defined")

    new_name = str(updates.get("name") or "").strip()
    if new_name and new_name != name:
        raise OntologyUpdateError(
            "immutable_name",
            "Renaming a predicate is not supported — existing triples reference "
            "it by name. Add the new predicate and delete this one when unused.",
        )

    updates = dict(updates)
    for field in ("domain", "range", "aliases"):
        if field in updates:
            updates[field] = _split_tokens(updates[field])

    _validate_predicate_fields(updates, predicates, name=name)

    for field in _PREDICATE_FIELDS:
        if field not in updates:
            continue
        value = updates[field]
        if value:
            entry[field] = value
        else:
            entry.pop(field, None)

    reload_result = await _write_ontology_yaml(
        data,
        vault=vault,
        writer=writer,
        contract_action=contract_action,
        trust_reason=trust_reason,
    )

    resolved = 0
    if automation_db is not None and updates.get("aliases"):
        from agntspace.memory.ontology_fallbacks import resolve_predicates

        resolved = await resolve_predicates(
            automation_db, [str(a) for a in updates["aliases"]],
        )

    # A new alternative name, or a definition that now allows a type it
    # refused, can give stored catch-all facts their relation back.
    retyped = _retype_adopted(graph)
    return {
        "updated": name,
        "reload": reload_result,
        "resolved_fallbacks": resolved,
        "retyped_facts": retyped,
        "message": f"Predicate '{name}' updated and ontology reloaded." + _retyped_note(retyped),
    }


async def add_predicate_aliases(
    *,
    vault,
    writer,
    name: str,
    aliases,
    automation_db=None,
    contract_action: str | None = None,
    trust_reason: str | None = None,
    graph=None,
) -> dict:
    """Make ``aliases`` other names of the existing predicate ``name``,
    keeping the names it already has (``update_predicate`` REPLACES the
    list). Their gap signals close and the facts written with them are
    re-typed, as for any alias. Returns ``update_predicate``'s result plus
    ``added_aliases`` (the names that were not already there)."""
    wanted = _split_tokens(aliases)
    if not wanted:
        raise OntologyUpdateError("invalid", "At least one other name is required")
    data = _read_ontology_yaml(vault)
    entry = next(
        (p for p in (data.get("predicates") or []) if str(p.get("name")) == name), None,
    )
    if entry is None:
        raise OntologyUpdateError("not_found", f"Predicate '{name}' is not defined")
    existing = _split_tokens(entry.get("aliases"))
    added = [a for a in dict.fromkeys(wanted) if a not in existing]
    result = await update_predicate(
        vault=vault,
        writer=writer,
        name=name,
        updates={"aliases": [*existing, *added]},
        automation_db=automation_db,
        contract_action=contract_action,
        trust_reason=trust_reason,
        graph=graph,
    )
    result["added_aliases"] = added
    return result


async def delete_predicate(
    *,
    vault,
    writer,
    name: str,
    usage_count: int = 0,
    contract_action: str | None = None,
    trust_reason: str | None = None,
) -> dict:
    """Delete a predicate nothing depends on.

    Refuses (each with a stable code, Rule 26) when the predicate is the
    catch-all, still carries live triples (``usage_count`` is the caller's
    true count from the graph — Rule 20), is another predicate's declared
    ``inverse``, or is referenced by an inference rule. The caller surfaces
    the reason; the user resolves the dependency first — their data is never
    cascaded away (Rule 28).
    """
    if name == _CATCH_ALL:
        raise OntologyUpdateError(
            "protected",
            f"'{_CATCH_ALL}' is the catch-all every unknown predicate degrades "
            f"to — it cannot be removed.",
        )

    data = _read_ontology_yaml(vault)
    predicates = list(data.get("predicates") or [])
    entry = next((p for p in predicates if str(p.get("name")) == name), None)
    if entry is None:
        raise OntologyUpdateError("not_found", f"Predicate '{name}' is not defined")

    if usage_count > 0:
        raise OntologyUpdateError(
            "in_use",
            f"{usage_count} triple(s) in the knowledge graph currently use "
            f"'{name}' — deleting it would orphan them. Retag or retract those "
            f"triples first.",
        )

    inverse_refs = sorted(
        str(p.get("name")) for p in predicates
        if p.get("inverse") == name and str(p.get("name")) != name
    )
    rule_refs = sorted(
        str(r.get("name") or f"rule #{i}")
        for i, r in enumerate(data.get("inference_rules") or [])
        if (r.get("if") or {}).get("predicate") == name
        or (r.get("then") or {}).get("predicate") == name
    )
    if inverse_refs or rule_refs:
        parts = []
        if inverse_refs:
            parts.append(f"inverse of: {', '.join(inverse_refs)}")
        if rule_refs:
            parts.append(f"inference rule(s): {', '.join(rule_refs)}")
        raise OntologyUpdateError(
            "has_dependents",
            f"'{name}' is still referenced ({'; '.join(parts)}). Remove those "
            f"references first.",
        )

    data["predicates"] = [p for p in predicates if str(p.get("name")) != name]
    reload_result = await _write_ontology_yaml(
        data,
        vault=vault,
        writer=writer,
        contract_action=contract_action,
        trust_reason=trust_reason,
    )
    return {
        "deleted": name,
        "reload": reload_result,
        "message": f"Predicate '{name}' removed and ontology reloaded.",
    }


async def update_entity_type(
    *,
    vault,
    writer,
    type_id: str,
    updates: dict,
    contract_action: str | None = None,
    trust_reason: str | None = None,
) -> dict:
    """Update the editable fields of an entity type (description, aliases).

    The type SET and each type's ``group`` are engine-bound (the EntityType
    enum) — a brand-new type is a code change, and callers surface it as such
    (Rule 26 ``code`` remedy) instead of writing YAML the loader would
    silently degrade to ``thing``. Note: alias REMOVALS fully apply on the
    next process start — the loader only ever adds to its alias map.
    """
    data = _read_ontology_yaml(vault)
    entity_types = list(data.get("entity_types") or [])
    entry = next((e for e in entity_types if str(e.get("id")) == type_id), None)
    if entry is None:
        raise OntologyUpdateError(
            "not_found", f"Entity type '{type_id}' is not defined in the ontology",
        )

    aliases = updates.get("aliases")
    if aliases is not None and not isinstance(aliases, list):
        raise OntologyUpdateError("invalid_aliases", "'aliases' must be a list")

    for field in _ENTITY_TYPE_FIELDS:
        if field not in updates:
            continue
        value = updates[field]
        if value:
            entry[field] = value
        else:
            entry.pop(field, None)

    reload_result = await _write_ontology_yaml(
        data,
        vault=vault,
        writer=writer,
        contract_action=contract_action,
        trust_reason=trust_reason,
    )
    return {
        "updated": type_id,
        "reload": reload_result,
        "message": f"Entity type '{type_id}' updated and ontology reloaded.",
    }


async def add_inference_rule(
    *,
    vault,
    writer,
    rule: dict,
    contract_action: str | None = None,
    trust_reason: str | None = None,
) -> dict:
    """Add an inference rule. Both predicates must already be defined —
    a rule over an unknown predicate would never fire (dead substrate)."""
    name = str(rule.get("name") or "").strip()
    if_predicate = str(rule.get("if_predicate") or "").strip()
    then_predicate = str(rule.get("then_predicate") or "").strip()
    swap = bool(rule.get("swap", False))
    if not name:
        raise OntologyUpdateError("missing_name", "Inference rule requires a 'name'")
    if not if_predicate or not then_predicate:
        raise OntologyUpdateError(
            "missing_predicate",
            "Inference rule requires both 'if_predicate' and 'then_predicate'",
        )

    data = _read_ontology_yaml(vault)
    defined = {str(p.get("name")) for p in (data.get("predicates") or [])}
    missing = [p for p in (if_predicate, then_predicate) if p not in defined]
    if missing:
        raise OntologyUpdateError(
            "unknown_predicate",
            f"Predicate(s) not defined in the ontology: {', '.join(missing)}",
        )

    rules = list(data.get("inference_rules") or [])
    if any(str(r.get("name")) == name for r in rules):
        raise OntologyUpdateError(
            "duplicate", f"Inference rule '{name}' already exists",
        )
    if any(
        (r.get("if") or {}).get("predicate") == if_predicate
        and (r.get("then") or {}).get("predicate") == then_predicate
        and bool((r.get("then") or {}).get("swap", False)) == swap
        for r in rules
    ):
        raise OntologyUpdateError(
            "duplicate",
            f"An identical rule (if {if_predicate} then {then_predicate}"
            f"{', swapped' if swap else ''}) already exists",
        )

    then_clause: dict[str, Any] = {"predicate": then_predicate}
    if swap:
        then_clause["swap"] = True
    rules.append({
        "name": name,
        "if": {"predicate": if_predicate},
        "then": then_clause,
    })
    data["inference_rules"] = rules

    reload_result = await _write_ontology_yaml(
        data,
        vault=vault,
        writer=writer,
        contract_action=contract_action,
        trust_reason=trust_reason,
    )
    return {
        "added": name,
        "reload": reload_result,
        "message": f"Inference rule '{name}' added and ontology reloaded.",
    }


async def delete_inference_rule(
    *,
    vault,
    writer,
    name: str,
    contract_action: str | None = None,
    trust_reason: str | None = None,
) -> dict:
    """Delete inference rule(s) by name. Returns how many were removed."""
    data = _read_ontology_yaml(vault)
    rules = list(data.get("inference_rules") or [])
    kept = [r for r in rules if str(r.get("name")) != name]
    removed = len(rules) - len(kept)
    if removed == 0:
        raise OntologyUpdateError(
            "not_found", f"Inference rule '{name}' is not defined",
        )
    data["inference_rules"] = kept

    reload_result = await _write_ontology_yaml(
        data,
        vault=vault,
        writer=writer,
        contract_action=contract_action,
        trust_reason=trust_reason,
    )
    return {
        "deleted": name,
        "removed": removed,
        "reload": reload_result,
        "message": f"Inference rule '{name}' removed and ontology reloaded.",
    }


def _ensure_ontology_loaded(vault) -> None:
    """Load the vocabulary from this vault when nothing is loaded yet (a
    process that has not built its graph), and otherwise pick up a change
    another process or a hand edit made to the file. Every read here
    starts with it, so none of them answers from an empty or a stale
    engine."""
    from agntspace.memory import ontology as onto

    if onto.PREDICATES:
        onto.refresh_if_changed()
        return
    skills_dir = onto.vault_skills_dir(vault)
    onto.load_ontology(str(skills_dir) if skills_dir else None)


async def build_ontology_overview(
    *,
    vault=None,
    graph=None,
    automation_db=None,
) -> dict:
    """The ONE ontology overview every surface reads (Rule 25 shared-path).

    The /api/ontology route, the CLI, and the ``update_ontology`` agent tool
    all render from this, so the schema the user sees and the schema the
    agent quotes cannot disagree. Usage numbers are TRUE counts from the
    live graph (Rule 20) — never estimates, never capped.

    Authoring truth comes from the RAW vault YAML (which distinguishes an
    adopted stub — no ``domain``/``range`` keys at all — from a deliberate
    any→literal predicate, a distinction the loaded engine state erases).
    Falls back to the loaded engine state when no vault YAML exists.
    """
    import asyncio

    from agntspace.memory import ontology as onto

    _ensure_ontology_loaded(vault)

    try:
        raw = _read_ontology_yaml(vault)
    except OntologyUpdateError:
        raw = {}

    # True usage counts from the live graph (sync scans → worker thread).
    # `usage_available=False` means UNKNOWN, not zero — surfaces must render
    # "—", never a 0 that reads as "safe to delete" (Rule 20).
    predicate_usage: dict[str, int] = {}
    type_usage: dict[str, int] = {}
    usage_available = False
    if graph is not None:
        try:
            predicate_usage = await asyncio.to_thread(graph.predicate_counts)
            usage_available = True
        except Exception:  # pragma: no cover - graph still booting
            log.debug("predicate_counts unavailable", exc_info=True)
        try:
            registry_stats = await asyncio.to_thread(graph.registry.stats)
            type_usage = dict(registry_stats.get("by_type") or {})
        except Exception:  # pragma: no cover - graph still booting
            log.debug("registry stats unavailable", exc_info=True)

    predicates: list[dict] = []
    raw_predicates = list(raw.get("predicates") or [])
    if raw_predicates:
        for entry in raw_predicates:
            pname = str(entry.get("name") or "")
            if not pname:
                continue
            predicates.append({
                "name": pname,
                "domain": list(entry.get("domain") or ["any"]),
                "range": list(entry.get("range") or ["literal"]),
                "inverse": entry.get("inverse"),
                "cardinality": entry.get("cardinality", "many"),
                "knowledge_type": entry.get("knowledge_type", "declarative"),
                "temporal": bool(entry.get("temporal", False)),
                "aliases": list(entry.get("aliases") or []),
                "description": str(entry.get("description") or ""),
                "usage": int(predicate_usage.get(pname, 0)),
                # No domain AND no range key = an adopted gap-detector stub
                # awaiting a real definition. A deliberate literal predicate
                # (status_is) always declares its domain.
                "is_stub": "domain" not in entry and "range" not in entry,
                "editable": True,
            })
    else:
        # No vault YAML (defaults / hardcoded load) — read-only effective view.
        for p in onto.list_predicates():
            p = dict(p)
            p.setdefault("temporal", False)
            p.setdefault("aliases", [])
            p["usage"] = int(predicate_usage.get(p["name"], 0))
            p["is_stub"] = False
            p["editable"] = False
            predicates.append(p)

    entity_types: list[dict] = []
    seen_ids: set[str] = set()
    for entry in raw.get("entity_types") or []:
        tid = str(entry.get("id") or "")
        if not tid:
            continue
        seen_ids.add(tid)
        entity_types.append({
            "id": tid,
            "group": str(entry.get("group") or ""),
            "aliases": list(entry.get("aliases") or []),
            "description": str(entry.get("description") or ""),
            "usage": int(type_usage.get(tid, 0)),
            "editable": bool(raw),
        })
    # Core enum types the YAML doesn't list (e.g. `thing`) still exist in the
    # engine and may hold entities — omitting them would under-report (Rule 20).
    for etype in onto.EntityType:
        if etype.value in seen_ids:
            continue
        group = next(
            (g for g, members in onto.ENTITY_GROUPS.items()
             if g != "any" and etype in members),
            "",
        )
        entity_types.append({
            "id": etype.value,
            "group": group,
            "aliases": [],
            "description": "",
            "usage": int(type_usage.get(etype.value, 0)),
            "editable": False,
        })

    inference_rules = [
        {
            "name": str(r.get("name") or ""),
            "if_predicate": (r.get("if") or {}).get("predicate", ""),
            "then_predicate": (r.get("then") or {}).get("predicate", ""),
            "swap": bool((r.get("then") or {}).get("swap", False)),
        }
        for r in (raw.get("inference_rules") or [])
    ]

    from agntspace.memory.ontology_fallbacks import merged_fallback_report

    # Every pending signal is COUNTED; only the most frequent are LISTED.
    # (`limit=-1` is SQLite's "no limit".) Before 2026-11-10 the count was
    # `len()` of the listed 100, so 399 pending signals read as 100 (Rule 20).
    all_signals = await merged_fallback_report(automation_db, limit=-1)
    signals = all_signals[:SIGNALS_LISTED]
    # What each listed signal is worth in stored facts: the catch-all facts
    # written with that wording, which defining it gives their relation
    # back. Absent (not 0) when the graph cannot say.
    if graph is not None and hasattr(graph, "fallback_wording_counts"):
        try:
            wording = await asyncio.to_thread(graph.fallback_wording_counts)
            signals = [{**s, "stored_facts": int(wording.get(s.get("predicate"), 0))} for s in signals]
        except Exception:  # pragma: no cover - graph still booting
            log.debug("fallback_wording_counts unavailable", exc_info=True)

    groups = {
        g: sorted(t.value for t in members)
        for g, members in onto.ENTITY_GROUPS.items()
        if g != "any"
    }

    return {
        "loaded_from": onto.get_loaded_from(),
        "usage_available": usage_available,
        "entity_types": entity_types,
        "groups": groups,
        "predicates": predicates,
        "inference_rules": inference_rules,
        "signals": signals,
        "counts": {
            "predicates": len(predicates),
            "entity_types": len(entity_types),
            "inference_rules": len(inference_rules),
            "signals": len(all_signals),
            "signals_listed": len(signals),
            "triples_total": int(sum(predicate_usage.values())),
        },
    }


# Vectors for the texts signal grouping compares, per embedding model. The
# texts are predicate names and descriptions: a few hundred short strings
# that rarely change, so they are embedded once per process.
_SIGNAL_VECTORS: dict[tuple[str, str], list[float]] = {}
_SIGNAL_VECTORS_KEPT = 20000  # arch:deterministic — a memory bound, not a decision
# The last grouping and the inputs it was computed from.
_SIGNAL_GROUPS_LAST: dict[str, Any] = {}


def _signal_vectors(embedder, texts: list[str], batch: int) -> tuple[dict[str, list[float]], str]:
    """Unit vectors for ``texts`` (blocking: call it in a thread). Returns
    ``(vectors, reason)``; ``reason`` says why some or all are missing, and
    whatever was embedded before the failure is still returned."""
    from agntspace.memory.ontology_signals import unit

    model = str(getattr(embedder, "model", "") or "")
    have = {t: _SIGNAL_VECTORS[(model, t)] for t in texts if (model, t) in _SIGNAL_VECTORS}
    missing = [t for t in texts if t not in have]
    reason = ""
    step = max(1, int(batch))
    for start in range(0, len(missing), step):
        chunk = missing[start:start + step]
        try:
            vectors = embedder.embed(chunk)
        except Exception as exc:
            reason = str(exc) or type(exc).__name__
            break
        if len(vectors) != len(chunk):
            reason = "the embedding model returned a different number of vectors than texts"
            break
        if len(_SIGNAL_VECTORS) + len(chunk) > _SIGNAL_VECTORS_KEPT:
            _SIGNAL_VECTORS.clear()
        for text, vector in zip(chunk, vectors, strict=True):
            have[text] = _SIGNAL_VECTORS[(model, text)] = unit(vector)
    return have, reason


async def build_signal_groups(
    *,
    automation_db=None,
    graph=None,
    vault=None,
    config: dict | None = None,
    embedder=None,
    signals: list[dict] | None = None,
) -> dict:
    """The pending gap signals grouped by what they mean, each group with
    the existing predicate it looks like another name for (if any).

    The ONE grouping every surface reads: ``GET /api/ontology/signals/groups``,
    the Signals tab, ``agntspace ontology signals``, the ``update_ontology``
    agent tool and the gap detector. ``config`` is the gap-detect skill's
    ``grouping:`` block; ``embedder`` is anything with ``embed(texts)``.
    Without one (or when it cannot be reached) signals are grouped by wording
    only, and ``embeddings`` says why. ``signals`` lets the detector group
    the rows it has already filtered.

    Suggests only. Nothing here changes the ontology."""
    import asyncio
    import copy

    from agntspace.memory import ontology as onto
    from agntspace.memory.ontology_fallbacks import merged_fallback_report
    from agntspace.memory.ontology_signals import group_signals, texts_to_embed

    _ensure_ontology_loaded(vault)
    cfg = dict(config or {})
    enabled = bool(cfg.get("enabled"))

    rows = signals
    if rows is None:
        rows = await merged_fallback_report(automation_db, limit=-1)
        if graph is not None and hasattr(graph, "fallback_wording_counts"):
            try:
                wording = await asyncio.to_thread(graph.fallback_wording_counts)
                rows = [{**r, "stored_facts": int(wording.get(r.get("predicate"), 0))} for r in rows]
            except Exception:  # pragma: no cover - graph still booting
                log.debug("fallback_wording_counts unavailable", exc_info=True)

    # A name-only stub has no description of its own (the gap detector's
    # sentence about where it came from says nothing about what it means).
    definitions = {
        name: ("" if getattr(pred, "stub", False) else str(pred.description or ""))
        for name, pred in onto.PREDICATES.items()
    }

    embeddings = {"available": False, "model": "", "reason": ""}
    vectors: dict[str, list[float]] = {}
    compared = 0
    if not enabled:
        embeddings["reason"] = "grouping is switched off"
    elif embedder is None:
        embeddings["reason"] = "no embedding model is configured"
    elif rows:
        # Only the most frequent signals are compared by meaning; the rest
        # are still grouped by wording, and the response says how many.
        limit = cfg.get("max_signals_by_meaning")
        limit = int(limit) if isinstance(limit, int) and not isinstance(limit, bool) and limit > 0 else len(rows)
        ranked = sorted(rows, key=lambda r: (-int(r.get("count") or 0), str(r.get("predicate") or "")))
        names = [str(r.get("predicate") or "") for r in ranked[:limit] if r.get("predicate")]
        texts = texts_to_embed(names, definitions)
        batch = cfg.get("embed_batch")
        batch = int(batch) if isinstance(batch, int) and not isinstance(batch, bool) and batch > 0 else len(texts)
        vectors, reason = await asyncio.to_thread(_signal_vectors, embedder, texts, batch)
        embeddings = {
            "available": bool(vectors) and not reason,
            "model": str(getattr(embedder, "model", "") or ""),
            "reason": reason,
        }
        compared = len(names) if vectors and not reason else 0
        if reason:
            # Half a comparison would group some signals by meaning and
            # silently not others. Wording only, and say so.
            vectors = {}

    # The comparison is a function of these inputs alone, and the Signals
    # tab asks again on every visit: keep the last answer.
    signature = repr((
        sorted((str(r.get("predicate")), int(r.get("count") or 0), r.get("stored_facts")) for r in rows or []),
        sorted(definitions.items()),
        sorted(onto.PREDICATE_ALIASES.items()),
        sorted((k, repr(v)) for k, v in cfg.items()) if enabled else None,
        embeddings["model"], len(vectors),
    ))
    if _SIGNAL_GROUPS_LAST.get("signature") == signature:
        result = copy.deepcopy(_SIGNAL_GROUPS_LAST["result"])
    else:
        result = await asyncio.to_thread(
            group_signals,
            rows or [],
            definitions=definitions,
            aliases=dict(onto.PREDICATE_ALIASES),
            config=cfg if enabled else {},
            vectors=vectors,
        )
        _SIGNAL_GROUPS_LAST.update(signature=signature, result=copy.deepcopy(result))
    result["enabled"] = enabled
    result["embeddings"] = embeddings
    result["counts"]["compared_by_meaning"] = compared
    result["thresholds"] = {
        key: cfg.get(key) for key in ("alias_similarity", "group_similarity")
    }
    return result


def _usage_unavailable() -> dict:
    return {
        "available": False, "triples_total": 0, "patterns": [],
        "patterns_total": 0, "off_schema_total": 0,
    }


async def build_ontology_usage(*, graph=None, vault=None) -> dict:
    """The observed side of the ontology: the shapes of the facts the graph
    holds, with TRUE counts (Rule 20), beside the engine's own verdict on
    each shape.

    One row per ``(subject_type, predicate, object_type)`` over ACTIVE
    triples; ``object_type`` is ``"literal"`` for a plain value. ``conforms``
    is what ``validate_triple`` says about that shape today — the same
    classifier the write gate runs, never a second derivation (Rule 26) — so
    a shape stored before a predicate's domain was narrowed shows up as off
    schema. A predicate the ontology no longer defines is reported with
    ``defined: False`` and is not validated (validating it would count a
    fallback that never happened).

    The route, the CLI and the ``update_ontology`` agent tool all read this.
    ``available: False`` means the graph could not answer: unknown, not zero.
    """
    import asyncio

    from agntspace.memory import ontology as onto

    _ensure_ontology_loaded(vault)
    if graph is None:
        return _usage_unavailable()
    try:
        raw = await asyncio.to_thread(graph.predicate_type_patterns)
    except Exception:  # pragma: no cover - graph still booting
        log.debug("predicate_type_patterns unavailable", exc_info=True)
        return _usage_unavailable()

    patterns: list[dict] = []
    off_schema_total = 0
    for (subject_type, predicate, object_type), count in raw.items():
        defined = predicate in onto.PREDICATES
        conforms = True
        reason = ""
        if defined:
            is_literal = object_type == "literal"
            verdict = onto.validate_triple(
                predicate,
                onto.resolve_entity_type(subject_type),
                None if is_literal else onto.resolve_entity_type(object_type),
                is_literal=is_literal,
            )
            if verdict.warnings or verdict.errors:
                conforms = False
                reason = (verdict.errors or verdict.warnings)[0]
        if not conforms:
            off_schema_total += int(count)
        patterns.append({
            "subject_type": subject_type,
            "predicate": predicate,
            "object_type": object_type,
            "count": int(count),
            "defined": defined,
            "conforms": conforms,
            "reason": reason,
        })
    patterns.sort(
        key=lambda r: (-r["count"], r["predicate"], r["subject_type"], r["object_type"]),
    )
    return {
        "available": True,
        "triples_total": int(sum(raw.values())),
        "patterns": patterns,
        "patterns_total": len(patterns),
        "off_schema_total": off_schema_total,
    }


def load_health_config(skill_loader=None) -> dict:
    """The ontology skill's ``config/health.yaml``: which predicates are
    filing facts, the targets, and the competency questions. From the skill
    loader (the vault's copy first) or, without one, the shipped file. An
    unreadable file is an empty config, which the read reports as such."""
    if skill_loader is not None:
        try:
            cfg = skill_loader.load_skill_config_file("ontology", "health.yaml")
            if isinstance(cfg, dict):
                return cfg
        except Exception:
            log.debug("ontology health config unreadable through the skill loader", exc_info=True)
    try:
        import yaml

        from agntspace.memory import ontology as onto

        path = onto.shipped_ontology_path()
        if path is not None:
            cfg = yaml.safe_load((Path(path).parent / "health.yaml").read_text(encoding="utf-8"))
            if isinstance(cfg, dict):
                return cfg
    except Exception:
        log.debug("shipped ontology health config unreadable", exc_info=True)
    return {}


def _share(part: int, whole: int) -> float | None:
    """``part / whole`` to four places, or None when there is nothing to
    divide by (an empty graph has no rate; it is not 0%)."""
    return round(part / whole, 4) if whole else None


def _target(targets: dict, key: str) -> float | None:
    value = targets.get(key)
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    return float(value) if 0.0 <= float(value) <= 1.0 else None


async def build_ontology_health(*, graph=None, vault=None, config: dict | None = None) -> dict:
    """How much of the graph the ontology actually describes, and which of
    the questions it exists to answer it can answer today.

    The ONE read behind ``GET /api/ontology/health``, the /ontology Health
    tab, ``agntspace ontology health`` and ``update_ontology(get_health)``.

    Three numbers, each with the counts it is made of:

    * catch-all rate: facts stored as ``related_to`` / all facts;
    * typed-entity share: entities whose type is known / all entities;
    * relation coverage: entities in at least one relationship fact / all.

    ``config`` is the ontology skill's health.yaml. The engine has no list
    of filing predicates, no targets and no questions of its own: without
    them those parts are empty and ``configured`` says so."""
    import asyncio

    from agntspace.memory import ontology as onto

    _ensure_ontology_loaded(vault)
    cfg = dict(config or {})
    structural = [str(p) for p in (cfg.get("structural_predicates") or []) if str(p).strip()]
    targets = cfg.get("targets") if isinstance(cfg.get("targets"), dict) else {}
    raw_questions = cfg.get("competency_questions") if isinstance(cfg.get("competency_questions"), list) else []

    if graph is None or not hasattr(graph, "ontology_coverage"):
        return {"available": False, "configured": bool(cfg)}
    try:
        coverage = await asyncio.to_thread(graph.ontology_coverage, structural)
        usage = await asyncio.to_thread(graph.predicate_counts)
        by_type = dict((graph.registry.stats() or {}).get("by_type") or {})
    except Exception:  # pragma: no cover - graph still booting
        log.debug("ontology health: graph not ready", exc_info=True)
        return {"available": False, "configured": bool(cfg)}

    untyped_names = {t.value for t in onto.UNTYPED_ENTITY_TYPES}
    entities = int(sum(by_type.values()))
    untyped = int(sum(n for name, n in by_type.items() if name in untyped_names))
    facts = int(coverage["facts"])

    defined = [name for name in onto.PREDICATES if name != _CATCH_ALL]
    in_use = [name for name in defined if usage.get(name)]

    numbers = {
        "catch_all_rate": _share(coverage["catch_all"], facts),
        "typed_entity_share": _share(entities - untyped, entities),
        "relation_coverage": _share(coverage["entities_in_relation"], entities),
    }
    limits = {
        "catch_all_rate": ("max", _target(targets, "catch_all_rate_max")),
        "typed_entity_share": ("min", _target(targets, "typed_entity_share_min")),
        "relation_coverage": ("min", _target(targets, "relation_coverage_min")),
    }
    checks = {}
    for key, (kind, limit) in limits.items():
        value = numbers[key]
        met = None
        if limit is not None and value is not None:
            met = value <= limit if kind == "max" else value >= limit
        checks[key] = {"value": value, "target": limit, "target_kind": kind, "met": met}

    questions = []
    for raw in raw_questions:
        if not isinstance(raw, dict) or not str(raw.get("id") or "").strip():
            continue
        names = [str(p).strip() for p in (raw.get("predicates") or []) if str(p).strip()]
        rows = []
        for name in names:
            canonical = onto.PREDICATE_ALIASES.get(name, name)
            rows.append({
                "name": canonical,
                "defined": canonical in onto.PREDICATES,
                "facts": int(usage.get(canonical, 0)),
            })
        total = sum(r["facts"] for r in rows)
        needed = raw.get("min_facts")
        needed = int(needed) if isinstance(needed, int) and not isinstance(needed, bool) and needed > 0 else 1
        if total >= needed:
            status = "answerable"
        elif not any(r["defined"] for r in rows):
            status = "no_predicate"
        else:
            status = "no_facts"
        questions.append({
            "id": str(raw["id"]).strip(),
            "question": str(raw.get("question") or "").strip(),
            "predicates": rows,
            "facts": total,
            "min_facts": needed,
            "status": status,
        })

    return {
        "available": True,
        "configured": bool(cfg),
        "facts": {
            "total": facts,
            "catch_all": int(coverage["catch_all"]),
            "filing": int(coverage["filing"]),
            "relationship": int(coverage["relationship"]),
        },
        "entities": {
            "total": entities,
            "untyped": untyped,
            "typed": entities - untyped,
            "in_relation": int(coverage["entities_in_relation"]),
            "untyped_types": sorted(untyped_names),
        },
        "predicates": {
            "defined": len(defined),
            "in_use": len(in_use),
            "unused": len(defined) - len(in_use),
        },
        "structural_predicates": structural,
        "numbers": checks,
        "questions": questions,
        "questions_total": len(questions),
        "questions_answerable": sum(1 for q in questions if q["status"] == "answerable"),
    }


def _vault_root(vault) -> Path | None:
    """The vault's ROOT: the folder that holds ``agntspace/``. A reader's own
    ``vault_dir`` is that inner folder on a real vault, and the proposal
    store wants the root. (Reading ``vault_dir`` as the root looked for
    proposals under ``agntspace/agntspace/`` and counted none, always: the
    first cut of the pipeline status did, and its test used a vault whose
    two folders were the same.)"""
    if vault is None:
        return None
    root = getattr(getattr(vault, "paths", None), "root_dir", None)
    if root is not None:
        return Path(root)
    vault_dir = getattr(vault, "vault_dir", None)
    if vault_dir is None:
        return None
    p = Path(vault_dir)
    return p.parent if p.name == "agntspace" else p


async def build_ontology_pipeline(
    *,
    vault=None,
    graph=None,
    automation_db=None,
    detector=None,
) -> dict:
    """Live status of every stage the ontology passes through — the numbers
    the /ontology "How it works" view prints on its diagram, and the same ones
    ``agntspace ontology status`` and the ``update_ontology`` agent tool report.

    Every figure is MEASURED here (Rule 20), and the detector's settings are
    read from the detector itself rather than restated in a UI string
    (Rule 26: a capability claim is measured, not typed). A block whose
    source is not ready says ``available: False`` — unknown, never zero.
    """
    import asyncio

    from agntspace.memory import ontology as onto
    from agntspace.memory.ontology_fallbacks import count_fallbacks

    _ensure_ontology_loaded(vault)

    vault_file = False
    try:
        vault_file = bool(_read_ontology_yaml(vault))
    except OntologyUpdateError:
        vault_file = False

    engine = {
        "loaded_from": onto.get_loaded_from(),
        "vault_file": vault_file,
        "entity_types": len(onto.EntityType),
        "predicates": len(onto.PREDICATES),
        "aliases": len(onto.PREDICATE_ALIASES),
        "inference_rules": len(onto.INFERENCE_RULES),
        "single_valued": sum(
            1 for p in onto.PREDICATES.values()
            if p.cardinality == onto.Cardinality.ONE
        ),
    }

    graph_block: dict = {"available": False}
    if graph is not None:
        try:
            counts = await asyncio.to_thread(graph.predicate_counts)
            registry_stats = await asyncio.to_thread(graph.registry.stats)
            rejections = dict(getattr(graph, "_rejection_stats", {}) or {})
            graph_block = {
                "available": True,
                "triples": int(sum(counts.values())),
                "predicates_in_use": len(counts),
                "catch_all": int(counts.get("related_to", 0)),
                "entities": int(registry_stats.get("active", 0)),
                # Since this process started; other processes keep their own.
                "rejected_wrong_type": int(rejections.get("ontology_error", 0)),
                "dropped_unknown": int(rejections.get("normalized_fallback", 0)),
            }
        except Exception:  # pragma: no cover - graph still booting
            log.debug("ontology pipeline: graph not ready", exc_info=True)

    min_count = int(getattr(detector, "min_count", 0) or 0) if detector is not None else 0
    signals: dict = {"available": automation_db is not None, "pending": 0, "at_threshold": 0}
    if automation_db is not None:
        signals["pending"] = await count_fallbacks(automation_db, min_count=1)
        grouping = getattr(detector, "grouping", None)
        if min_count and isinstance(grouping, dict) and grouping.get("enabled"):
            # Counted the way the detector counts: wordings that mean the
            # same thing together (the shared grouping, Rule 25).
            grouped = await build_signal_groups(
                automation_db=automation_db,
                vault=vault,
                config=grouping,
                embedder=getattr(detector, "_embedder", None),
            )
            signals["at_threshold"] = sum(
                1 for g in grouped["groups"] if int(g.get("count") or 0) >= min_count
            )
            signals["groups"] = int(grouped["counts"]["groups"])
            signals["grouped_by"] = str(grouped.get("by") or "")
        elif min_count:
            signals["at_threshold"] = await count_fallbacks(
                automation_db, min_count=min_count,
            )

    detector_block: dict = {"available": detector is not None}
    if detector is not None:
        detector_block.update({
            "enabled": bool(detector.enabled),
            "cadence_hours": float(detector.cadence_hours),
            "min_count": min_count,
            "max_proposals_per_cycle": int(detector.max_proposals_per_cycle),
        })

    proposals: dict = {"available": False, "pending": 0}
    vault_root = _vault_root(vault)
    if vault_root is not None:
        try:
            from agntspace.automation.capability_proposals import list_pending

            pending = await asyncio.to_thread(list_pending, vault_root, "ontology-predicate")
            proposals = {"available": True, "pending": len(pending)}
        except Exception:
            log.debug("ontology pipeline: proposals unreadable", exc_info=True)

    return {
        "engine": engine,
        "graph": graph_block,
        "signals": signals,
        "detector": detector_block,
        "proposals": proposals,
    }
