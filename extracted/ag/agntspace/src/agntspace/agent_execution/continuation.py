"""Portable, recipient-neutral handoff material for a fresh attempt."""

from __future__ import annotations

import json
from dataclasses import dataclass

from agntspace.agent_execution.context import ContextCandidate, ContextSnapshot
from agntspace.agent_execution.models import ExecutionEventKind
from agntspace.security.prompt_guard import neutralize_injection_patterns

_MAX_PRIOR_OUTPUT_CHARS = 20_000


@dataclass(frozen=True)
class ContinuationMaterial:
    candidates: tuple[ContextCandidate, ...]
    categories: frozenset[str]
    unresolved_effects: tuple[dict, ...]
    source_policy: str
    source_operations: frozenset[str]


async def build_continuation_material(
    *,
    parent_attempt_id: str,
    store,
    results,
    snapshots,
) -> ContinuationMaterial:
    """Export memory, visible output and effect receipts, never opaque state."""
    parent = await store.get_execution_record(parent_attempt_id)
    if parent is None:
        raise ValueError("parent_attempt_not_found")

    candidates: list[ContextCandidate] = []
    categories: set[str] = set()
    prior: ContextSnapshot | None = await snapshots.load(parent["context_snapshot_ref"])
    if prior is not None:
        for excerpt in prior.excerpts:
            candidates.append(ContextCandidate(
                source=excerpt.source,
                content=excerpt.content,
                provenance=excerpt.provenance,
                trust=excerpt.trust,
                category=excerpt.category,
            ))
            categories.add(excerpt.category)

    result = await results.load(parent_attempt_id) if results is not None else None
    output = str(getattr(result, "output_text", "") or "")
    if not output:
        events = await store.list_events(parent_attempt_id)
        output = "".join(
            str(event.payload.get("text") or "")
            for event in events
            if event.kind is ExecutionEventKind.OUTPUT_DELTA
        )
    operations = frozenset(parent.get("allowed_operations", ()))
    if output:
        category = "handoff_tool_output" if operations or "handoff_tool_output" in categories else "handoff_output"
        candidates.append(ContextCandidate(
            source=f"agent-runs/{parent_attempt_id}/visible-output",
            content=neutralize_injection_patterns(output[-_MAX_PRIOR_OUTPUT_CHARS:]),
            provenance=f"agent-attempt:{parent_attempt_id}",
            trust="untrusted",
            category=category,
        ))
        categories.add(category)

    effects = await store.continuation_effects(parent_attempt_id)
    unresolved = tuple(
        effect for effect in effects
        if effect["state"] == "unknown" and not effect["resolution"]
    )
    receipts = tuple(
        {
            "call_id": effect["call_id"],
            "tool": effect["tool"],
            "state": effect["state"],
            "resolution": effect["resolution"],
        }
        for effect in effects
        if effect["state"] != "unknown" or effect["resolution"]
    )
    patch = await store.get_patch_proposal(parent_attempt_id)
    receipt_payload: dict[str, object] = {
        "attempt_id": parent_attempt_id,
        "effects": receipts,
    }
    if patch is not None:
        receipt_payload["patch"] = {
            "manifest_sha256": patch["manifest_sha256"],
            "state": patch["state"],
            "applied_at": patch["applied_at"],
            "receipt_available": patch["receipt_available"],
        }
    if receipts or patch is not None:
        candidates.append(ContextCandidate(
            source=f"agent-runs/{parent_attempt_id}/effect-receipts",
            content=json.dumps(receipt_payload, sort_keys=True, separators=(",", ":")),
            provenance=f"agntspace-effect-ledger:{parent_attempt_id}",
            trust="system_receipt",
            category="effect_receipt",
        ))
        categories.add("effect_receipt")

    return ContinuationMaterial(
        tuple(candidates), frozenset(categories), unresolved,
        str(parent.get("policy_revision", "")), operations,
    )
