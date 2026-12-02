"""Best-effort LLM metadata for an optimization — name, description, and change descriptor.

Two small, self-contained generators, both ``mistral-small-latest`` by default and both
best-effort (a failure never fails the search — the optimization just goes without the metadata):

1. :func:`generate_metadata` — a human-friendly ``name`` + ``description`` from the goal prompt
   (``steer``), the system being optimized, and the objectives. Computed before the create-first
   POST so the optimization reads legibly from the moment it appears in AI Studio (see OBS-2150).
2. :func:`generate_change_descriptor` — a short ``summary`` of the system-prompt changes plus a
   ``rationale`` for why the winner is better, diffing the baseline vs winner params, plus the code
   patches of the winner's lineage when the optimizer sent diffs. Computed at finalize
   (success / best_attempt only) and stored in the ``outcome`` JSONB.

Both mirror ``LLMMutator`` in :mod:`reflection`: one ``chat.complete_async`` call with a strict
``json_schema`` response format, parsed defensively.
"""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import structlog
from mistralai.client.models.jsonschema import JSONSchema
from mistralai.client.models.responseformat import ResponseFormat

from mistralai.evaluations.optimization._completion import answer_text

logger = structlog.get_logger(__name__)

_MAX_VALUE_CHARS = 2000  # per-field cap so a long system prompt can't blow up the metadata prompt
_MAX_NAME_CHARS = 100  # matches CreateOptimizationRequest.name's StringConstraints(max_length=100)
_MAX_DESCRIPTION_CHARS = 2000  # matches Dora's DESCRIPTION_MAX_LENGTH
_MAX_PATCH_CHARS = 4000  # per trial patch in the change descriptor prompt
_MAX_CODE_CHANGES_CHARS = 12000  # all trial patches together
# A param whose value is a commit id on both sides is a pointer, not the change: the patch says what moved.
_COMMIT_ID = re.compile(r"^[0-9a-f]{7,64}$")


@dataclass(frozen=True)
class CodeChange:
    """One trial's patch on the way from the baseline to the winner."""

    gen: str
    hypothesis: str | None
    patch: str


_METADATA_SYSTEM_PROMPT = """\
You write a short, human-friendly name and description for a prompt-optimization run, so a \
teammate scanning a list can tell at a glance what it was about.

You are given the user's optimization goal (what they want to improve), the system being \
optimized (its tunable fields and current values), and the objectives (what each score measures).

Return ONLY a JSON object with:
- "name": a concise title, at most 8 words and 100 characters, no trailing punctuation \
(e.g. "Reduce JSON parse errors in extractor"). If a goal is stated, name the run after it.
- "description": one or two plain sentences describing what this optimization is trying to \
improve and on what system. No jargon, no restating the field names verbatim."""

_CHANGE_SYSTEM_PROMPT = """\
You summarize the conclusion of a prompt-optimization run for a teammate reading the results.

You are given the user's optimization goal (if any), the verdict and score change, and a diff of \
the system configuration (each changed field's value before and after). When the optimizer edited \
code, you also get the code changes: one patch per trial from the baseline to the winner, oldest \
first; they are the real change. The "winner" is the configuration the optimizer selected.

Return ONLY a JSON object with:
- "summary": one or two sentences describing what actually changed in the system \
prompt/configuration (the concrete edits), not the scores.
- "rationale": one or two sentences on why the winning configuration is better — tie the changes \
to the goal and the score improvement. Be specific and honest; do not oversell a marginal gain."""


def _truncate(value: Any) -> str:
    text = value if isinstance(value, str) else json.dumps(value, default=str)
    return text if len(text) <= _MAX_VALUE_CHARS else text[:_MAX_VALUE_CHARS] + "…"


def _describe_steer(steer: str | None) -> str:
    if not steer:
        return ""
    return f"Optimization goal (what the user wants to improve):\n{steer}\n\n"


def _describe_params(system_name: str, params: dict[str, Any]) -> str:
    fields = "\n".join(f"- {name}: {_truncate(value)}" for name, value in params.items())
    return f'System "{system_name}" fields:\n{fields or "(none)"}\n\n'


def _describe_objectives(objectives: list[dict[str, Any]]) -> str:
    if not objectives:
        return ""
    lines = []
    for o in objectives:
        detail = o.get("description") or "(no description)"
        lines.append(f"- {o.get('name')} ({o.get('direction')}): {detail}")
    return "Objectives (what each score measures):\n" + "\n".join(lines) + "\n\n"


def _describe_diff(baseline_params: dict[str, Any], winner_params: dict[str, Any]) -> str:
    """The fields whose value changed between baseline and winner, each shown before → after.

    Only changed keys are surfaced — the whole point of the descriptor is *what moved*."""
    keys = [k for k in winner_params if baseline_params.get(k) != winner_params.get(k)]
    if not keys:
        return "Configuration diff: (no field-level changes detected)\n\n"
    blocks = [
        f"- {key}:\n  before: {_truncate(baseline_params.get(key))}\n  after:  {_truncate(winner_params.get(key))}"
        for key in keys
    ]
    return "Configuration diff (baseline → winner):\n" + "\n".join(blocks) + "\n\n"


def _is_commit_id(value: Any) -> bool:
    return isinstance(value, str) and _COMMIT_ID.match(value) is not None


def _describe_code_changes(code_changes: Sequence[CodeChange]) -> str:
    """Each trial's patch on the winner's lineage, oldest first, cut to fit the prompt."""
    blocks: list[str] = []
    budget = _MAX_CODE_CHANGES_CHARS
    for change in code_changes:
        if budget <= 0:
            blocks.append(f"(patches of later trials left out, {len(code_changes) - len(blocks)} more)")
            break
        patch = change.patch[: min(_MAX_PATCH_CHARS, budget)]
        cut = "\n… (patch cut)" if len(patch) < len(change.patch) else ""
        budget -= len(patch)
        hypothesis = (change.hypothesis or "").strip().splitlines()
        title = f"Trial {change.gen}: {hypothesis[0]}" if hypothesis else f"Trial {change.gen}"
        blocks.append(f"{title}\n```diff\n{patch}{cut}\n```")
    return "Code changes (baseline → winner, one patch per trial):\n" + "\n\n".join(blocks) + "\n\n"


def _describe_changes(
    baseline_params: dict[str, Any], winner_params: dict[str, Any], code_changes: Sequence[CodeChange]
) -> str:
    """The config diff, plus the code changes when the lineage has patches. Commit-id params are
    left out then: ``sha → sha`` says nothing the patches do not."""
    if not code_changes:
        return _describe_diff(baseline_params, winner_params)
    params = {
        key: value
        for key, value in winner_params.items()
        if not (_is_commit_id(value) and _is_commit_id(baseline_params.get(key)))
    }
    baseline = {key: baseline_params.get(key) for key in params}
    config = _describe_diff(baseline, params) if params != baseline else ""
    return f"{config}{_describe_code_changes(code_changes)}"


def _metadata_response_format() -> ResponseFormat:
    schema: dict[str, Any] = {
        "type": "object",
        "properties": {"name": {"type": "string"}, "description": {"type": "string"}},
        "required": ["name", "description"],
        "additionalProperties": False,
    }
    return ResponseFormat(
        type="json_schema",
        json_schema=JSONSchema(name="optimization_metadata", schema_definition=schema, strict=True),
    )


def _change_response_format() -> ResponseFormat:
    schema: dict[str, Any] = {
        "type": "object",
        "properties": {"summary": {"type": "string"}, "rationale": {"type": "string"}},
        "required": ["summary", "rationale"],
        "additionalProperties": False,
    }
    return ResponseFormat(
        type="json_schema",
        json_schema=JSONSchema(name="optimization_change_descriptor", schema_definition=schema, strict=True),
    )


async def _complete(client: Any, model: str, system: str, user: str, response_format: ResponseFormat) -> dict[str, Any]:
    response = await client.chat.complete_async(
        model=model,
        temperature=0.3,  # metadata should be stable, not creative
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        response_format=response_format,
    )
    raw = json.loads(answer_text(response.choices[0].message.content))
    return raw if isinstance(raw, dict) else {}


async def generate_metadata(
    client: Any,
    model: str,
    *,
    steer: str | None,
    system_name: str,
    system_params: dict[str, Any],
    objectives: list[dict[str, Any]],
) -> tuple[str | None, str | None]:
    """A human-friendly ``(name, description)`` for the optimization, or ``(None, None)`` on failure.

    Best-effort: any error (network, bad JSON, empty fields) degrades to ``(None, None)`` so the
    caller falls back cleanly (the backend then names it ``Optimization #N``)."""
    user = (
        f"{_describe_steer(steer)}"
        f"{_describe_params(system_name, system_params)}"
        f"{_describe_objectives(objectives)}"
        "Write the name and description."
    )
    try:
        raw = await _complete(client, model, _METADATA_SYSTEM_PROMPT, user, _metadata_response_format())
    except Exception as e:
        logger.warning("Failed to generate optimization name/description", error=str(e))
        return None, None
    name = raw.get("name")
    description = raw.get("description")
    name = name.strip()[:_MAX_NAME_CHARS] if isinstance(name, str) and name.strip() else None
    description = (
        description.strip()[:_MAX_DESCRIPTION_CHARS] if isinstance(description, str) and description.strip() else None
    )
    return name, description


async def generate_change_descriptor(
    client: Any,
    model: str,
    *,
    steer: str | None,
    verdict: str,
    summary: str,
    baseline_params: dict[str, Any],
    winner_params: dict[str, Any],
    code_changes: Sequence[CodeChange] | None = None,
) -> dict[str, str] | None:
    """A ``{summary, rationale}`` describing the winning change, or ``None`` on failure.

    ``code_changes`` are the winner lineage's patches (baseline → winner), when the optimizer sent
    diffs. Best-effort: any error degrades to ``None`` so finalize proceeds without the descriptor."""
    user = (
        f"{_describe_steer(steer)}"
        f"Verdict: {verdict}\n"
        f"Score summary: {summary}\n\n"
        f"{_describe_changes(baseline_params, winner_params, code_changes or ())}"
        "Write the summary and rationale."
    )
    try:
        raw = await _complete(client, model, _CHANGE_SYSTEM_PROMPT, user, _change_response_format())
    except Exception as e:
        logger.warning("Failed to generate optimization change descriptor", error=str(e))
        return None
    summary_out = raw.get("summary")
    rationale_out = raw.get("rationale")
    if not (isinstance(summary_out, str) and summary_out.strip()):
        return None
    if not (isinstance(rationale_out, str) and rationale_out.strip()):
        return None
    return {"summary": summary_out.strip(), "rationale": rationale_out.strip()}
