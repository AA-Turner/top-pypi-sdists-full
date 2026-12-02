"""Default reflective mutator — the "propose" step of GEPA, in two stages.

1. **Diagnosis** (``reflection_model``): read the parent's failures + judge rationales and
   write, in natural language, what is going wrong and what should change.
2. **Mutation** (``mutation_model``): read that diagnosis and the current values and emit
   the new tunable values (plus a short reasoning).

Splitting the two — like DeepEval's GEPA — lets you pair a cheap diagnosis model with a
stronger rewrite model (creativity matters most in the rewrite). The whole thing is
replaceable: pass ``GEPA(mutator=your_callable)`` to swap it entirely. The diagnosis +
edit reasoning are recorded on each candidate's run metadata.
"""

import json
from typing import Any

import structlog
from mistralai.client.models.jsonschema import JSONSchema
from mistralai.client.models.responseformat import ResponseFormat
from mistralai.client.utils import BackoffStrategy, RetryConfig

from mistralai.evaluations.optimization._completion import answer_text
from mistralai.evaluations.optimization.search_space import Scalar, Tunable, coerce
from mistralai.evaluations.optimization.types import Failure, MutationRequest, MutationResult

logger = structlog.get_logger(__name__)

_MAX_FAILURES = 6
_MAX_OUTPUT_CHARS = 800
_HYPOTHESIS_KEY = "hypothesis"

# Retry the mutator's own inference calls on transient errors so a passing 429 doesn't abort a whole
# optimization (the diagnose/rewrite calls are on the search's critical path). Scoped to these
# SDK-owned completions via a per-call `retries=`, rather than a client-wide default — user task and
# scorer calls stay under the caller's control (see the "rate limits" guide). Bounded exponential
# backoff (jitter added by the SDK's retry util); intervals in milliseconds. These are chat-only
# calls, so retrying connection errors just risks a re-generation, never a duplicated side effect.
_INFERENCE_RETRY = RetryConfig(
    strategy="backoff",
    backoff=BackoffStrategy(initial_interval=1_000, max_interval=30_000, exponent=2.0, max_elapsed_time=60_000),
    retry_connection_errors=True,
)

_DIAGNOSIS_SYSTEM_PROMPT = """\
You diagnose why an LLM pipeline is underperforming. You are given the current values of \
some tunable fields and a set of failing examples, each with the grader's rationale. You may \
also be given the user's steering instructions — advisory context about the problem they care about.

Write a concise diagnosis (a few sentences): what is going wrong, which tunable fields are \
responsible, and what should change. Treat any steering instructions as guidance, not as the \
objective: use them only when consistent with the objectives and gates below (those are the \
source of truth for scoring and selection); if they conflict, optimize for the objectives and \
gates. If a metric is failing across almost all examples \
(e.g. near zero everywhere), say so explicitly and recommend a decisive, aggressive change \
on that axis rather than a timid tweak. Do not write the new values yourself — just the \
diagnosis."""

_MUTATION_SYSTEM_PROMPT = """\
You rewrite the configuration of an LLM pipeline. You are given the current tunable values \
and a diagnosis of what is going wrong. Propose improved values that act on the diagnosis \
while preserving what already works.

Rules:
- Return ONLY a JSON object with a "hypothesis" field plus one field per tunable name mapping \
to its new value.
- The "hypothesis" is one short, forward-looking sentence describing what THIS change tries to \
improve and why — a bet about this attempt, phrased about the new configuration (e.g. "Making \
the format instruction explicit should cut the JSON parse errors"). Do NOT restate the diagnosis \
of the previous attempt.
- Keep the value type: an instruction stays a string, a numeric knob stays a number.
- When the diagnosis calls for a decisive change, be bold — do not hedge.
- Respect any stated bounds on numeric fields."""


def _describe_tunable(name: str, slot: Tunable, current: Scalar) -> str:
    bounds = f" (bounds {slot.bounds})" if slot.bounds is not None else ""
    return f"- {name}{bounds}\n  current value: {json.dumps(current)}"


def _describe_failure(failure: Failure) -> str:
    output = str(failure.output)
    if len(output) > _MAX_OUTPUT_CHARS:
        output = output[:_MAX_OUTPUT_CHARS] + "…"
    rationales = "\n".join(f"    [{name}] {text}" for name, text in failure.rationales.items())
    return (
        f"- input: {json.dumps(failure.input_record, default=str)[:_MAX_OUTPUT_CHARS]}\n"
        f"  output: {output}\n"
        f"  score: {failure.score:.3f}\n"
        f"  rationales:\n{rationales or '    (none)'}"
    )


def _current_values(request: MutationRequest) -> dict[str, Scalar]:
    return request.parent.overrides or {name: slot.seed for name, slot in request.tunables.items()}


def _describe_steer(steer: str | None) -> str:
    """The user's steering instructions — advisory context on the problem they care about. Placed
    first to orient the diagnosis, but the objectives/gates remain the source of truth for scoring."""
    if not steer:
        return ""
    return (
        f"User steering instructions (advisory — the objectives and gates below are the source of truth):\n{steer}\n\n"
    )


def _describe_objectives(objectives: list[dict[str, Any]]) -> str:
    if not objectives:
        return ""
    return "Objectives (what each score measures):\n" + "\n".join(_describe_objective(o) for o in objectives) + "\n\n"


def _describe_objective(o: dict[str, Any]) -> str:
    parts = [f"weight {o.get('weight', 1)}", str(o.get("direction"))]
    if o.get("target"):
        parts.append(f"target {o['target']}")
    # Surface a declared normalization window so the mutator sees the score is rescaled.
    lo, hi = o.get("min_value"), o.get("max_value")
    if lo is not None and hi is not None:
        parts.append(f"normalized over [{lo}, {hi}]")
    return f"- {o['name']} ({', '.join(parts)}): {o.get('description') or '(no description)'}"


def _fmt(value: Any) -> str:
    return f"{value:.3f}" if isinstance(value, int | float) and not isinstance(value, bool) else "n/a"


def _describe_parent_scores(request: MutationRequest) -> str:
    """The parent's per-evaluator breakdown: the objective value (avg), and for a gated metric the
    target (on the statistic it targets), the actual value on that statistic, and the verdict.
    Without this the mutator sees only the aggregate (which a single-metric collapse can mask) and
    never learns *why* a candidate was rejected — just that it was."""
    report = request.parent.gate_report
    if not report:
        return ""
    lines = []
    for e in report:
        line = f"- {e['name']}: avg {_fmt(e.get('avg'))}"
        if e.get("failed_records"):
            records = e.get("records", 0)
            failed = e["failed_records"]
            line += f" on {records - failed}/{records} records, {failed} failed"
        if e.get("target"):
            verdict = "PASS" if e.get("passed") else "FAILED"
            line += f"; gate [{e['target']}] actual {_fmt(e.get('actual'))} → {verdict}"
        lines.append(line)
    gate = "yes" if request.parent.passed_goals else "NO — rejected until every target is met"
    return f"Current scores (gates passed: {gate}):\n" + "\n".join(lines) + "\n\n"


def _describe_history(history: list[dict[str, Any]]) -> str:
    if not history:
        return ""
    lines = [f"  score {a.get('score')}: {json.dumps(a.get('overrides'))}" for a in history]
    return "Already tried (do NOT repeat these):\n" + "\n".join(lines) + "\n\n"


def build_diagnosis_prompt(request: MutationRequest) -> str:
    """Assemble the diagnosis prompt from the goal, objectives, current values, and failures."""
    current = _current_values(request)
    fields = "\n".join(_describe_tunable(name, slot, current[name]) for name, slot in request.tunables.items())
    failures = "\n".join(_describe_failure(f) for f in request.parent.failures[:_MAX_FAILURES])
    return (
        f"{_describe_steer(request.steer)}"
        f"Tunable fields:\n{fields}\n\n"
        f"{_describe_objectives(request.objectives)}"
        f"{_describe_parent_scores(request)}"
        f"Failing examples (lowest-scoring):\n{failures or '(none)'}"
    )


def build_mutation_prompt(request: MutationRequest, diagnosis: str) -> str:
    """Assemble the rewrite prompt from the current values, objectives, diagnosis, history."""
    current = _current_values(request)
    fields = "\n".join(_describe_tunable(name, slot, current[name]) for name, slot in request.tunables.items())
    return (
        f"Tunable fields:\n{fields}\n\n"
        f"{_describe_objectives(request.objectives)}"
        f"{_describe_parent_scores(request)}"
        f"Diagnosis:\n{diagnosis}\n\n"
        f"{_describe_history(request.history)}"
        f"Propose something meaningfully different from what was already tried. "
        f"Return the improved JSON object for: {list(request.tunables)}"
    )


def _json_type(value: Scalar) -> str:
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "number"
    return "string"


def mutation_response_format(tunables: dict[str, Tunable]) -> ResponseFormat:
    """A strict JSON schema for the rewrite: a ``hypothesis`` string + one typed field per
    tunable. Structured outputs make capturing the values and hypothesis reliable — no
    best-effort parsing of free-form JSON."""
    properties: dict[str, Any] = {"hypothesis": {"type": "string"}}
    for name, slot in tunables.items():
        properties[name] = {"type": _json_type(slot.seed)}
    schema: dict[str, Any] = {
        "type": "object",
        "properties": properties,
        "required": ["hypothesis", *tunables],
        "additionalProperties": False,
    }
    return ResponseFormat(
        type="json_schema",
        json_schema=JSONSchema(name="prompt_mutation", schema_definition=schema, strict=True),
    )


class LLMMutator:
    """A two-stage :data:`Mutator`: diagnose with ``reflection_model``, rewrite with ``mutation_model``."""

    def __init__(self, client: Any, reflection_model: str, mutation_model: str) -> None:
        self._client = client
        self._reflection_model = reflection_model
        self._mutation_model = mutation_model

    async def _complete(self, model: str, system: str, user: str, *, response_format: Any = None) -> str:
        kwargs: dict[str, Any] = {}
        if response_format is not None:
            kwargs["response_format"] = response_format
        response = await self._client.chat.complete_async(
            model=model,
            temperature=0.7,  # some diversity in proposals
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            retries=_INFERENCE_RETRY,
            **kwargs,
        )
        return answer_text(response.choices[0].message.content)

    async def __call__(self, request: MutationRequest) -> MutationResult:
        # The diagnosis is a backward-looking read of the parent's failures. It steers the rewrite
        # but is deliberately NOT persisted — only the forward-looking hypothesis is (see OBS-2053).
        diagnosis = await self._complete(
            self._reflection_model, _DIAGNOSIS_SYSTEM_PROMPT, build_diagnosis_prompt(request)
        )
        proposal = await self._complete(
            self._mutation_model,
            _MUTATION_SYSTEM_PROMPT,
            build_mutation_prompt(request, diagnosis),
            response_format=mutation_response_format(request.tunables),
        )
        return parse_proposal(proposal, request.tunables, request.parent.overrides)


def _load_proposal(content: Any) -> dict[str, Any] | None:
    """The rewrite reply as a JSON object, or ``None`` (with a warning) when it is unusable.

    Only the reply length and the error kind are logged, never the reply itself: it can echo the
    user's prompts and data."""
    text = content if isinstance(content, str) else ""
    if not text.strip():
        logger.warning("Mutation reply is empty, keeping the parent values", reply_length=len(text))
        return None
    try:
        raw = json.loads(text)
    except json.JSONDecodeError as e:
        logger.warning(
            "Mutation reply is not valid JSON, keeping the parent values",
            reply_length=len(text),
            error_type=type(e).__name__,
            error_position=e.pos,
        )
        return None
    if not isinstance(raw, dict):
        logger.warning(
            "Mutation reply is not a JSON object, keeping the parent values",
            reply_length=len(text),
            reply_type=type(raw).__name__,
        )
        return None
    return raw


def parse_proposal(
    content: Any,
    tunables: dict[str, Tunable],
    fallback: dict[str, Scalar],
) -> MutationResult:
    """Coerce the rewrite JSON into a valid MutationResult; fall back to the parent on any miss."""
    seed = {name: slot.seed for name, slot in tunables.items()}
    base = fallback or seed
    raw = _load_proposal(content)
    if raw is None:
        return MutationResult(overrides={name: base[name] for name in tunables}, hypothesis=None)

    overrides: dict[str, Scalar] = {}
    proposed = 0
    rejected: list[str] = []
    for name, slot in tunables.items():
        # A missing key, or an explicit JSON null, means "no proposal for this slot": keep the
        # parent's current value rather than coercing None into a bogus scalar.
        if raw.get(name) is None:
            overrides[name] = base[name]
            continue
        proposed += 1
        try:
            overrides[name] = coerce(slot, raw[name])
        except (ValueError, TypeError, OverflowError):
            rejected.append(name)
            overrides[name] = base[name]

    # Slot names only, never the proposed values or the reply's own keys: they are model output.
    if rejected:
        logger.warning("Mutation reply has unusable tunable values, keeping the parent values for them", slots=rejected)
    elif not proposed:
        logger.warning(
            "Mutation reply has no tunable value, keeping the parent values",
            expected_slots=list(tunables),
            received_keys=len(raw),
        )

    hypothesis = raw.get(_HYPOTHESIS_KEY)
    return MutationResult(overrides=overrides, hypothesis=hypothesis if isinstance(hypothesis, str) else None)
