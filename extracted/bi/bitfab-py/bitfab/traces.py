from __future__ import annotations

import asyncio
import time
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any, Literal, TypedDict, cast
from urllib.parse import quote

from typing_extensions import NotRequired, TypeGuard

from bitfab.assertion_status import (
    Assignee,
    Justification,
    StatusFields,
    with_status_fields,
)
from bitfab.categories import CategorySummary
from bitfab.http import HttpClient
from bitfab.properties import PropertyKind
from bitfab.replay import TokenUsage
from bitfab.warn_once import warn_once

TraceTargetOccurrence = Literal["first", "last"] | int

TraceAssertionSource = Literal["human", "agent"]
AssertionKind = Literal["bitfab", "external"]
"""Who decides an assertion. ``"bitfab"`` (the default): Bitfab decides it on
every scenario run, with its code where it has some and the LLM judge otherwise.
``"external"``: Bitfab never judges it; your own system posts each verdict with
``verdicts.save_external``. An external assertion takes no code, and an
assertion's kind is set when it is created and never changes."""
AssertionEvidenceParameterType = Literal[
    "string", "number", "boolean", "object", "array", "null", "unknown"
]
AssertionEvidenceSpanType = Literal[
    "llm", "agent", "function", "guardrail", "handoff", "custom"
]

ASSERTIONS_PATH = "/api/sdk/traces/assertions"
SEARCH_PATH = "/api/sdk/traces/search"
PROPERTY_VALUES_PATH = "/api/sdk/traces/propertyValues"


class PropertyValueInput(TypedDict):
    """One property value to save on a trace.

    ``name`` names a property the trace's trace function already has (define
    it with ``client.properties.save``); an unknown name is refused with a 400.
    ``value`` is a finite number for a ``"metric"`` and one of the property's
    options for a ``"classification"``. ``None`` removes the trace's value.
    """

    name: str
    value: float | str | None


class TracePropertyValuesUpdate(TypedDict):
    """The property values to save on one trace, as one entry of ``save_property_values_all``."""

    traceId: str
    values: list[PropertyValueInput]


class TracePropertyValue(TypedDict):
    """A property value saved on a trace.

    ``value`` is a number for a ``"metric"`` and one of ``options`` for a
    ``"classification"``. ``options`` is the property's full list of options,
    empty for a metric. ``traceFunctionKey`` is the trace function that defines
    the property. A value belongs to the trace it was saved on, so a scenario run of
    that trace does not carry it. Bitfab's judges read a trace's values.
    """

    traceId: str
    propertyId: str
    traceFunctionKey: str
    name: str
    kind: PropertyKind
    value: float | str
    options: list[str]
    source: Literal["external"]
    updatedAt: str


class TraceSearchEntry(TypedDict):
    """One trace from ``search``.

    ``properties`` holds the trace's properties keyed by property name, for
    example ``{"intent": "billing", "resolution_time_seconds": 184}``: a
    number for a metric, the chosen option for a classification, ``{}`` when
    none is saved. ``get_property_values`` reads each value's kind and
    options.
    """

    id: str
    traceFunctionKey: str | None
    name: str | None
    status: Literal["pending", "completed", "failed", "dropped"]
    createdAt: str
    callerMetadata: dict[str, str]
    experimentId: str | None
    durationMs: int | None
    tokens: TokenUsage | None
    properties: dict[str, float | str]


class TraceSearchResult(TypedDict):
    traces: list[TraceSearchEntry]
    nextCursor: str | None
    hasMore: bool


class OutputTarget(TypedDict):
    kind: Literal["output"]


class SpanTarget(TypedDict):
    kind: Literal["span"]
    name: str
    occurrence: NotRequired[TraceTargetOccurrence]


TraceTarget = OutputTarget | SpanTarget


class AssertionCode(TypedDict):
    """Code that decides an assertion's verdict from a run's spans, or hands the decision to the LLM judge.

    ``source`` is the body of an async JavaScript function called with
    ``spans`` (each ``{name, index, hasData}``, in start order, without its
    data), ``input``, and ``output``. It reads span data with
    ``await named("span name")``, which returns
    ``{name, index, input, output, metadata}`` for each span with that name,
    or ``await span.data()``. It returns ``"pass"``, ``"fail"``, or
    ``"defer"``, or ``{result, reason}``. ``"pass"`` and ``"fail"`` decide
    the verdict with no judge call. ``"defer"`` hands the decision to the LLM
    judge, and may be returned as ``{result: "defer", reason, data}``, where
    ``reason`` and ``data`` are both optional and ``data`` is what the code
    found that the judge needs to decide (such as the sent email's subject
    and body). The judge reads the reason and data alongside the run. Code
    that throws counts as ``"defer"`` with no data. It gets one second of
    compute and may load the data of at most 50 spans within ten seconds.
    ``spanNames`` lists every span name the code expects a correct run to
    produce; a name missing from a scenario run and from the function's other
    sampled runs marks the code broken instead of failing the scenario run.
    """

    source: str
    spanNames: list[str]


class TraceAssertion(StatusFields):
    """A saved assertion. ``category_assertion_id`` is a deprecated alias carrying the same value as ``category_id``.

    ``scenarioId`` is the scenario the assertion belongs to, or ``None`` when
    its trace has no scenario.

    ``codeHints`` holds pointers for whoever writes code to check the
    assertion: span names, field paths, which span holds the answer. The LLM
    judge never reads them. It is ``None`` when there are none.

    ``passCriteria`` and ``failCriteria`` are deprecated: write the assertion
    specific enough to need no criteria, and put where to look in
    ``codeHints``. They are still returned, and the LLM judge still reads them
    on an assertion that has them.
    """

    id: str
    traceId: str
    scenarioId: str | None
    assertion: str
    humanNote: str | None
    category_id: str | None
    category_assertion_id: str | None
    category: CategorySummary | None
    passCriteria: str | None
    failCriteria: str | None
    codeHints: str | None
    targetOnEvaluatedTrace: TraceTarget | None
    kind: AssertionKind
    code: AssertionCode | None
    codeBrokenReason: str | None
    codeOff: bool
    source: TraceAssertionSource
    justification: Justification | None
    categoryJustification: Justification | None
    assignee: Assignee | None
    createdAt: str
    updatedAt: str


AssertionRewriteStatus = Literal[
    "pending", "rewritten", "unchanged", "not_checked", "check_failed"
]


class AssertionRewrite(TypedDict):
    """What the guided rewrite did to one entry sent to a save.

    The check runs on Bitfab in the background after the text is saved as
    sent. ``status`` is ``pending`` while the check runs, usually under a
    minute, and its lists stay empty until it finishes. It then reads
    ``rewritten`` when the sent text broke the writing rules and the rewritten
    text replaced it in place, ``unchanged`` when it passed as sent, or
    ``check_failed`` when the check could not run or had not finished 15
    minutes after the save, in which case the text stays as sent and ``error``
    says why. ``not_checked`` means the rewrite was skipped or the entry
    carried no assertion text. A save returns ``pending`` for every checked
    entry, and ``assertions.get`` returns the result once the check finishes.
    ``sentAssertion`` is the text the caller sent, or None when the entry sent
    none. ``changes``
    has one sentence per change saying what changed and why.
    ``separateAssertions`` holds other claims the sent text bundled together.
    Save each one as its own assertion. ``unresolved`` lists problems that
    rewording could not fix, and what to do about each.
    """

    status: AssertionRewriteStatus
    sentAssertion: str | None
    changes: list[str]
    separateAssertions: list[str]
    unresolved: list[str]
    error: str | None


class SavedTraceAssertion(TraceAssertion):
    """An assertion returned by a save, with what the guided rewrite did to the entry sent for it."""

    rewrite: AssertionRewrite


class ReadTraceAssertion(TraceAssertion):
    """An assertion returned by ``assertions.get``, with its latest guided rewrite, or None when no check ever ran on it."""

    rewrite: AssertionRewrite | None


class AssertionEvidenceParameter(TypedDict):
    name: str
    type: AssertionEvidenceParameterType


class AssertionVerdictEvidence(TypedDict):
    """One candidate quote for a verdict's evidence. Save only ``spanId`` and ``text`` as the verdict's evidence."""

    spanId: str
    text: str
    sourceField: str
    spanName: str | None
    parameters: list[AssertionEvidenceParameter]
    spanType: AssertionEvidenceSpanType
    isMocked: bool


AssertionLabelEvidence = AssertionVerdictEvidence


class AssertionEvidenceError(RuntimeError):
    pass


def parse_assertion_evidence_response(
    response: dict[str, Any], trace_id: str, assertion_id: str
) -> list[AssertionVerdictEvidence]:
    target = f"assertion {assertion_id} on trace {trace_id}"
    if "evidence" not in response:
        raise AssertionEvidenceError(f"The response for {target} carries no evidence")
    evidence = response["evidence"]
    if not isinstance(evidence, list):
        raise AssertionEvidenceError(
            f"Evidence for {target} came back as "
            f"{type(evidence).__name__} instead of a list"
        )
    return [
        _parse_assertion_evidence_item(item, position, target)
        for position, item in enumerate(evidence)
    ]


def _parse_assertion_evidence_item(
    item: object, position: int, target: str
) -> AssertionVerdictEvidence:
    if not isinstance(item, dict):
        raise AssertionEvidenceError(
            f"Evidence item {position} for {target} came back as "
            f"{type(item).__name__} instead of an object"
        )
    missing = sorted(AssertionVerdictEvidence.__required_keys__ - item.keys())
    if missing:
        raise AssertionEvidenceError(
            f"Evidence item {position} for {target} is missing {', '.join(missing)}"
        )
    span_id = item["spanId"]
    if not isinstance(span_id, str) or not span_id:
        raise AssertionEvidenceError(
            f"Evidence item {position} for {target} has "
            f"{span_id!r} where a spanId belongs"
        )
    return cast(AssertionVerdictEvidence, item)


class ScenarioSource(TypedDict):
    spanId: str
    sourceField: Literal["input", "output"]
    text: str


ScenarioTrigger = TypedDict(
    "ScenarioTrigger",
    {
        "inputId": int | None,
        "inputType": str,
        "channel": str,
        "from": str,
        "to": str | None,
        "cc": str | None,
        "subject": str | None,
        "type": str,
        "eventTime": str,
        "eventTimeSource": Literal["message date", "run start"],
        "source": Literal["request", "run instructions"],
        "content": str,
        "contentPassages": list[str],
        "contentIsWholeMessage": bool,
        "sources": list[ScenarioSource],
    },
)


ScenarioDataOrigin = TypedDict(
    "ScenarioDataOrigin",
    {
        "section": str,
        "channel": str | None,
        "from": str | None,
        "to": str | None,
        "cc": str | None,
        "subject": str | None,
        "sentAtText": str | None,
    },
)


class ScenarioHistoryEntry(TypedDict):
    role: Literal["thread start", "fact"]
    kind: str
    quote: str
    summary: str | None
    origin: ScenarioDataOrigin | None
    sentAt: str | None
    weekday: str | None
    sincePrevious: str | None
    source: NotRequired[ScenarioSource | None]


class ScenarioRecordInput(TypedDict):
    """One record your own systems hold that relates to the run, such as a
    message, a memory, or an order, as sent to ``save_scenario``.

    ``kind`` is any name for the kind of record, such as ``"memory"``.
    ``ref`` is your own pointer to the record, such as ``"Memory:812"``. ``at``
    is when the record came to exist, as an ISO 8601 time, or ``None``.
    ``asOf`` is ``"run"`` when the record is as it was at the run and ``"now"``
    when no history is kept for it. ``quote`` is the exact text Bitfab looks
    for in the run's spans, or ``None`` to look for ``text`` instead.
    """

    kind: str
    ref: str
    at: str | None
    asOf: Literal["run", "now"]
    title: str
    text: str
    quote: str | None


class ScenarioRecord(ScenarioRecordInput):
    """A saved record. ``source`` is the span Bitfab found it in, or ``None``
    when it shows up in none of the run's spans.
    """

    source: ScenarioSource | None


class ScenarioFilledColumns(TypedDict):
    absentNullable: list[str]
    defaultedNonNullable: list[str]


class ScenarioSourcesCoverage(TypedDict):
    """How fully each kind of data was read. It may carry more keys than these."""

    filledColumns: ScenarioFilledColumns
    calendarExcludedCount: NotRequired[int]


class ScenarioDataSources(TypedDict):
    """Where a scenario's records came from.

    ``frameAt`` is when the run started, ``capturedAt`` is when its data was
    captured or ``None``, ``windows`` is how many days each windowed kind
    reaches, and ``coverage`` is how fully each kind of data was read.
    """

    frameAt: str
    capturedAt: str | None
    windows: dict[str, float]
    coverage: ScenarioSourcesCoverage


class ScenarioData(TypedDict):
    """A scenario's data. ``records`` and ``sources`` are absent when none
    have been saved.
    """

    hasHistory: bool
    topic: str
    history: list[ScenarioHistoryEntry]
    missing: list[str]
    records: NotRequired[list[ScenarioRecord]]
    sources: NotRequired[ScenarioDataSources]


class SaveScenarioData(TypedDict):
    """The whole data object sent to ``save_scenario``. It has no records: the
    saved records are kept, and ``records`` on ``save_scenario`` replaces them.
    A data object read back from ``get_scenario`` can be sent as it is, and its
    ``records`` and ``sources`` are left out of the request.
    """

    hasHistory: bool
    topic: str
    history: list[ScenarioHistoryEntry]
    missing: list[str]


class ScenarioDataAppend(TypedDict, total=False):
    history: list[ScenarioHistoryEntry]
    missing: list[str]


class ScenarioAction(TypedDict):
    """One thing the run did, such as a tool it called or a message it sent.

    ``details`` holds what the action was given. ``result`` is what came back,
    or ``None`` when nothing did. ``failed`` is ``True`` when the action
    errored. ``at`` is when it happened, or ``None`` when that is not known.
    """

    name: str
    details: dict[str, Any]
    result: str | None
    failed: bool
    at: str | None


class ScenarioActualOutcome(TypedDict):
    """What one run in this scenario actually did, never what it should have done.

    ``summary`` says it in a sentence or two, and ``actions`` lists what the run
    did in order. ``source`` names the span the outcome was read from, on this
    trace or another trace linked to the same scenario. Leave it out or set it
    to ``None`` when there is no such span. Bitfab never fills this in, so it
    holds only what a caller saved.
    """

    summary: str
    actions: list[ScenarioAction]
    source: NotRequired[ScenarioSource | None]


class _ActualOutcomeUnset:
    pass


_ACTUAL_OUTCOME_UNSET = _ActualOutcomeUnset()


ScenarioCreationStatus = Literal["empty", "generating", "created", "error"]


class ScenarioGeneration(TypedDict):
    """What ``generate_scenario`` started.

    ``status`` is ``"started"`` when Bitfab is building the scenario in the
    background, and ``"already_generated"`` when the trace already has one, so
    nothing was started and ``scenarioId`` names it. ``scenarioId`` is ``None``
    while the trace has no scenario yet. ``creationStatus`` is the scenario's
    creation status right after the call, the same one ``get_scenario`` reads.
    """

    status: Literal["started", "already_generated"]
    traceId: str
    scenarioId: str | None
    creationStatus: ScenarioCreationStatus


class Scenario(TypedDict):
    """The scenario built from a trace, in any creation state.

    ``creationStatus`` is ``"empty"`` when nothing has started building it,
    ``"generating"`` while Bitfab builds it or waits for the scenario callback
    to save it, ``"created"`` once it is built, and ``"error"`` when building
    failed, with ``creationError`` saying why. ``trigger``, ``data``,
    ``triggerSummary``, and ``dataSummary`` are ``None`` until the scenario is
    built.
    """

    id: str
    createdAt: str
    updatedAt: str
    organizationId: str
    traceFunctionId: str
    sourceTraceId: str
    extractor: Literal["noah"]
    name: str
    description: str
    trigger: ScenarioTrigger | None
    data: ScenarioData | None
    actualOutcome: ScenarioActualOutcome | None
    categories: list[CategorySummary]
    triggerSummary: str | None
    dataSummary: str | None
    creationStatus: ScenarioCreationStatus
    creationError: str | None


AssertionGenerationStatus = Literal["running", "completed", "failed"]


class AssertionGeneration(TypedDict):
    status: AssertionGenerationStatus
    error: str | None
    assertionIds: list[str]
    startedAt: str
    finishedAt: str | None


class TraceAssertionsResult(TypedDict):
    assertions: list[ReadTraceAssertion]
    inheritedFrom: str | None
    generation: AssertionGeneration | None


class SaveAssertion(TypedDict):
    """One assertion to save.

    ``invariantId`` names the invariant the assertion checks. Pass it on
    every new assertion: some organizations already refuse one without it. Omit it when editing an
    assertion by its ``id`` to keep the invariant it has.

    Omit ``category_id`` to preserve the existing category, or pass ``None`` to
    clear it. ``category_assertion_id`` is a deprecated alias for ``category_id``;
    when both are set, ``category_id`` wins. Pass ``code`` to set the
    assertion's code, ``None`` to remove it so the LLM judge decides every
    run, or omit it to keep the current code. The code is run on the
    scenario's run before saving, and the save is refused when it throws, runs out of time,
    or returns something other than a result. Bitfab may also write code for
    an assertion on its own after the save, in the background.

    Pass ``codeOff=True`` to keep the code but have the LLM judge decide every
    run, for code that turns out to be wrong, and ``False`` to use the code
    again. Bitfab writes no code for an assertion whose code is off, and new
    code leaves the setting as it is. Removing the code turns it back on.
    Omit it to keep the current setting.

    ``codeHints`` holds pointers for whoever writes code to check the
    assertion: span names, field paths, which span holds the answer. The LLM
    judge never reads them, so never put a requirement there: it belongs in
    ``assertion``. Omit it to keep the current hints, or pass an empty string
    or ``None`` to clear them. Changing only the hints does not return the
    assertion to draft.

    ``passCriteria`` and ``failCriteria`` are deprecated: write the assertion
    specific enough to need no criteria, and put where to look in
    ``codeHints``. They are still accepted, and the LLM judge still reads them
    on an assertion that has them.

    Pass ``kind="external"`` only on the save that creates the assertion, for
    one Bitfab never judges: your own system posts its verdicts with
    ``verdicts.save_external``, and it takes no code. A different kind on an
    edit is refused, so omit it there.
    """

    category_id: NotRequired[str | None]
    category_assertion_id: NotRequired[str | None]
    id: NotRequired[str]
    invariantId: NotRequired[str]
    assertion: str
    humanNote: NotRequired[str | None]
    passCriteria: NotRequired[str | None]
    failCriteria: NotRequired[str | None]
    codeHints: NotRequired[str | None]
    targetOnEvaluatedTrace: NotRequired[TraceTarget | None]
    kind: NotRequired[AssertionKind | None]
    code: NotRequired[AssertionCode | None]
    codeOff: NotRequired[bool]
    justification: NotRequired[Justification | None]
    categoryJustification: NotRequired[Justification | None]
    assigneeEmail: NotRequired[str | None]


class TraceAssertionsUpdate(TypedDict):
    traceId: str
    assertions: list[SaveAssertion]


DEFAULT_GENERATION_TIMEOUT_SECONDS = 600.0
GENERATION_POLL_INTERVAL_SECONDS = 2.0


class _GenerateAssertionsResponse(TypedDict):
    generation: AssertionGeneration
    assertions: list[TraceAssertion]


class AssertionGenerationError(RuntimeError):
    def __init__(self, message: str, trace_id: str) -> None:
        super().__init__(message)
        self.trace_id = trace_id


class AssertionGenerationTimeoutError(AssertionGenerationError, TimeoutError):
    pass


def _generation_payload(
    guidance: str | None, category_ids: list[str] | None, regenerate: bool | None
) -> dict[str, Any]:
    payload: dict[str, Any] = {}
    if guidance is not None:
        payload["guidance"] = guidance
    if category_ids is not None:
        payload["categoryIds"] = category_ids
    if regenerate is not None:
        payload["regenerate"] = regenerate
    return payload


def _is_generation_finished(
    generation: AssertionGeneration | None, trace_id: str
) -> TypeGuard[AssertionGeneration]:
    if generation is None or generation["status"] == "running":
        return False
    if generation["status"] == "failed":
        raise AssertionGenerationError(
            f"Assertion generation for trace {trace_id} failed: "
            f"{generation['error'] or 'no reason recorded'}. "
            "Pass regenerate=True to try again.",
            trace_id,
        )
    return True


def _drafts_in_generation_order(
    result: TraceAssertionsResult, generation: AssertionGeneration
) -> list[TraceAssertion]:
    by_id = {assertion["id"]: assertion for assertion in result["assertions"]}
    return [by_id[id_] for id_ in generation["assertionIds"] if id_ in by_id]


def _generation_timed_out(
    trace_id: str, timeout: float
) -> AssertionGenerationTimeoutError:
    return AssertionGenerationTimeoutError(
        f"Assertion generation for trace {trace_id} did not finish within "
        f"{timeout:g} seconds. Generation keeps running on Bitfab. Call "
        "get_assertions and read its generation field to check its status.",
        trace_id,
    )


def _wire_assertion(assertion: SaveAssertion) -> dict[str, Any]:
    entry: dict[str, Any] = dict(assertion)
    if "category_assertion_id" not in entry:
        return entry
    warn_once(
        "deprecated-category-assertion-id",
        "SaveAssertion.category_assertion_id is deprecated; pass category_id instead.",
    )
    legacy = entry.pop("category_assertion_id")
    entry.setdefault("category_id", legacy)
    return entry


def _wire_updates(updates: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    return [
        {
            **update,
            "assertions": [
                _wire_assertion(assertion) for assertion in update["assertions"]
            ],
        }
        for update in updates
    ]


def _save_assertions_payload(
    updates: Sequence[Mapping[str, Any]],
    source: TraceAssertionSource,
    skip_guided_rewrite: bool,
) -> dict[str, Any]:
    return {
        "updates": _wire_updates(updates),
        "source": source,
        "guidedRewrite": not skip_guided_rewrite,
    }


def _fill_status_fields(assertions: Any) -> Any:
    if not isinstance(assertions, list):
        return assertions
    return [
        with_status_fields(assertion) if isinstance(assertion, dict) else assertion
        for assertion in assertions
    ]


def _from_wire_assertions_read(result: Any) -> Any:
    if isinstance(result, dict) and "assertions" in result:
        return {**result, "assertions": _fill_status_fields(result["assertions"])}
    return result


def _trace_assertions_path(trace_id: str, suffix: str = "") -> str:
    return f"/api/sdk/traces/{quote(trace_id, safe='')}/assertions{suffix}"


def _trace_property_values_path(trace_id: str) -> str:
    return f"/api/sdk/traces/{quote(trace_id, safe='')}/propertyValues"


def _trace_scenario_path(trace_id: str) -> str:
    return f"/api/sdk/traces/{quote(trace_id, safe='')}/scenario"


_RECORDS_KEYS_IN_DATA = ("records", "sources")


def _scenario_payload(
    name: str | None,
    description: str | None,
    trigger: ScenarioTrigger | None,
    data: SaveScenarioData | None,
    append_data: ScenarioDataAppend | None,
    actual_outcome: ScenarioActualOutcome | _ActualOutcomeUnset | None,
    records: list[ScenarioRecordInput] | None = None,
    sources: ScenarioDataSources | None = None,
) -> dict[str, Any]:
    if records is not None:
        others = [
            name,
            description,
            trigger,
            data,
            append_data,
        ]
        if any(value is not None for value in others) or not isinstance(
            actual_outcome, _ActualOutcomeUnset
        ):
            raise ValueError(
                "Pass records on their own, with only sources beside them, not "
                "with name, description, trigger, data, append_data, "
                "or actual_outcome."
            )
        payload: dict[str, Any] = {"records": records}
        if sources is not None:
            payload["sources"] = sources
        return payload
    if sources is not None:
        raise ValueError("Pass sources only together with records.")
    if data is not None and append_data is not None:
        raise ValueError(
            "Pass data to replace the scenario's data or append_data to add to it, "
            "not both."
        )
    fields: dict[str, Any] = {
        "name": name,
        "description": description,
        "trigger": trigger,
        "data": None
        if data is None
        else {
            key: value
            for key, value in data.items()
            if key not in _RECORDS_KEYS_IN_DATA
        },
        "appendData": append_data,
    }
    payload = {key: value for key, value in fields.items() if value is not None}
    if not isinstance(actual_outcome, _ActualOutcomeUnset):
        payload["actualOutcome"] = actual_outcome
    if not payload:
        raise ValueError(
            "save_scenario needs at least one of name, description, trigger, "
            "data, append_data, or actual_outcome."
        )
    return payload


def _search_time(value: datetime | str) -> str:
    if isinstance(value, str):
        return value
    if value.tzinfo is None:
        return value.isoformat() + "Z"
    return value.isoformat()


class TracesClient:
    def __init__(self, http_client: HttpClient) -> None:
        self._http_client = http_client

    def search(
        self,
        *,
        trace_function_key: str | None = None,
        caller_metadata: dict[str, str] | None = None,
        name: str | None = None,
        name_contains: str | None = None,
        experiment_id: str | None = None,
        created_after: datetime | str | None = None,
        created_before: datetime | str | None = None,
        cursor: str | None = None,
        limit: int | None = None,
    ) -> TraceSearchResult:
        """Search traces by trace function, caller metadata, name, or experiment.

        ``trace_function_key`` alone lists that function's traces, newest first.
        ``caller_metadata`` matches up to 10 key/value pairs exactly and every
        pair must match, ignoring case; each result's ``callerMetadata`` comes
        back in the case it was recorded in. ``name`` matches the trace name's
        words in order, so "Order ABC" also matches "Order ABC 123", and it
        matches whole words rather than inside a word. ``name_contains`` matches
        any part of the name, including inside a word, and needs at least 3
        characters. Both name filters ignore case. ``experiment_id`` returns
        only the traces that experiment's scenario runs produced. ``created_after`` and
        ``created_before`` keep traces created at or after, and at or before,
        the given time: a ``datetime`` (a naive one is read as UTC) or an ISO
        8601 string. They narrow the other filters and cannot be the only one.
        Supplying more than one filter narrows the search, and at least one of
        ``trace_function_key``, ``caller_metadata``, ``name``,
        ``name_contains``, or ``experiment_id`` is required. Each result
        carries its ``durationMs`` and ``tokens``, either of which is None when
        not recorded. Pass ``nextCursor`` from the result as ``cursor`` to
        fetch another page.
        """
        payload: dict[str, Any] = {}
        if caller_metadata is not None:
            payload["callerMetadata"] = caller_metadata
        if name is not None:
            payload["name"] = name
        if name_contains is not None:
            payload["nameContains"] = name_contains
        if experiment_id is not None:
            payload["experimentId"] = experiment_id
        if trace_function_key is not None:
            payload["traceFunctionKey"] = trace_function_key
        if created_after is not None:
            payload["createdAfter"] = _search_time(created_after)
        if created_before is not None:
            payload["createdBefore"] = _search_time(created_before)
        if cursor is not None:
            payload["cursor"] = cursor
        if limit is not None:
            payload["limit"] = limit
        result = self._http_client.request(SEARCH_PATH, payload)
        return result  # type: ignore[return-value]

    def get_assertions(self, trace_id: str) -> TraceAssertionsResult:
        """Read the assertions on one trace.

        Deprecated: use ``client.assertions.get`` with the scenario's id. A
        trace id keeps working for now.
        """
        return _from_wire_assertions_read(
            self._http_client.get(_trace_assertions_path(trace_id))
        )

    def save_assertions(
        self,
        trace_id: str,
        assertions: list[SaveAssertion],
        source: TraceAssertionSource = "agent",
        *,
        skip_guided_rewrite: bool = False,
    ) -> list[SavedTraceAssertion]:
        """Save assertions on one trace. Works like ``save_assertions_all`` for a single trace.

        Deprecated: use ``client.assertions.save`` with the scenario's id. A
        trace id keeps working for now and saves on the trace's scenario.
        Organizations that require a scenario refuse a new assertion sent with
        a trace id.

        Returns once the text is saved. Each entry with assertion text comes
        back with ``rewrite["status"] == "pending"`` while Bitfab checks it
        against the writing rules in the background and, when it breaks
        one, rewrites it in place, usually within a minute. Read the result
        later with ``get_assertions``, whose rows carry ``rewrite``. Pass ``skip_guided_rewrite=True`` to save the text exactly as sent with
        no check.

        Pass the ``invariantId`` each new assertion checks. Saving
        assertions yourself will be deprecated soon: Bitfab will create them
        from your invariants and scenarios.
        """
        return self.save_assertions_all(
            [{"traceId": trace_id, "assertions": assertions}],
            source=source,
            skip_guided_rewrite=skip_guided_rewrite,
        )

    def _save_confirmed_external(
        self, trace_id: str, assertion: str
    ) -> SavedTraceAssertion:
        entry: SaveAssertion = {"assertion": assertion, "kind": "external"}
        result = self._http_client.request(
            ASSERTIONS_PATH,
            {
                **_save_assertions_payload(
                    [{"traceId": trace_id, "assertions": [entry]}], "agent", True
                ),
                "confirmNewExternal": True,
            },
        )
        (saved,) = _fill_status_fields(list(result["assertions"]))
        return saved

    def save_assertions_all(
        self,
        updates: list[TraceAssertionsUpdate],
        source: TraceAssertionSource = "agent",
        *,
        skip_guided_rewrite: bool = False,
    ) -> list[SavedTraceAssertion]:
        """Save assertions on several traces in one request.

        Deprecated: use ``client.assertions.save_all`` with each scenario's id.
        A trace id keeps working for now and saves on the trace's scenario.
        Organizations that require a scenario refuse a new assertion sent with
        a trace id.

        Returns once the text is saved as sent. Bitfab then checks each entry's
        assertion text against the writing rules in the background and, when it
        breaks one (two claims in one, a condition, a value pointed at
        instead of stated, an id from the recorded run, or wording that cannot
        be measured), rewrites it in place into one well-formed assertion,
        usually within a minute.

        The returned assertions line up one to one with the entries sent. Each
        one's ``rewrite`` reads ``pending`` when its text is being checked, and
        ``not_checked`` when the rewrite was skipped or the entry sent no text.
        Read the result later with ``get_assertions``: each row's ``rewrite``
        says whether the text was rewritten, left unchanged, or could not be
        checked. Save every text in ``rewrite["separateAssertions"]`` as its
        own assertion, and act on anything in ``rewrite["unresolved"]``.
        An entry's ``code`` is run on its trace before anything is saved, and
        code that throws, runs out of time, or returns something other than a
        result refuses the save. Pass ``skip_guided_rewrite=True`` to save the
        text exactly as sent with no check.

        Pass the ``invariantId`` each new assertion checks. Saving
        assertions yourself will be deprecated soon: Bitfab will create them
        from your invariants and scenarios.
        """
        if not updates:
            return []
        result = self._http_client.request(
            ASSERTIONS_PATH,
            _save_assertions_payload(updates, source, skip_guided_rewrite),
        )
        return _fill_status_fields(list(result["assertions"]))

    def generate_assertions(
        self,
        trace_id: str,
        *,
        guidance: str | None = None,
        category_ids: list[str] | None = None,
        regenerate: bool | None = None,
        timeout: float = DEFAULT_GENERATION_TIMEOUT_SECONDS,
    ) -> list[TraceAssertion]:
        """Draft assertions from one trace and wait for them.

        Deprecated: it drafts from a trace, and organizations that require a
        scenario and an invariant refuse it. Write the assertions yourself with
        ``client.assertions.save`` and the scenario's id.
        """
        started: _GenerateAssertionsResponse = self._http_client.request(  # type: ignore[assignment]
            _trace_assertions_path(trace_id, "/generate"),
            _generation_payload(guidance, category_ids, regenerate),
        )
        if _is_generation_finished(started["generation"], trace_id):
            return _fill_status_fields(started["assertions"])
        deadline = time.monotonic() + timeout
        while True:
            if time.monotonic() >= deadline:
                raise _generation_timed_out(trace_id, timeout)
            time.sleep(GENERATION_POLL_INTERVAL_SECONDS)
            read = self.get_assertions(trace_id)
            generation = read.get("generation")
            if _is_generation_finished(generation, trace_id):
                return _drafts_in_generation_order(read, generation)

    async def generate_assertions_async(
        self,
        trace_id: str,
        *,
        guidance: str | None = None,
        category_ids: list[str] | None = None,
        regenerate: bool | None = None,
        timeout: float = DEFAULT_GENERATION_TIMEOUT_SECONDS,
    ) -> list[TraceAssertion]:
        """Draft assertions from one trace and wait for them without blocking the event loop.

        Deprecated: it drafts from a trace, and organizations that require a
        scenario and an invariant refuse it. Write the assertions yourself with
        ``client.assertions.save`` and the scenario's id.
        """
        started = cast(
            _GenerateAssertionsResponse,
            await asyncio.to_thread(
                self._http_client.request,
                _trace_assertions_path(trace_id, "/generate"),
                _generation_payload(guidance, category_ids, regenerate),
            ),
        )
        if _is_generation_finished(started["generation"], trace_id):
            return _fill_status_fields(started["assertions"])
        deadline = time.monotonic() + timeout
        while True:
            if time.monotonic() >= deadline:
                raise _generation_timed_out(trace_id, timeout)
            await asyncio.sleep(GENERATION_POLL_INTERVAL_SECONDS)
            read = await asyncio.to_thread(self.get_assertions, trace_id)
            generation = read.get("generation")
            if _is_generation_finished(generation, trace_id):
                return _drafts_in_generation_order(read, generation)

    def archive_assertions(self, trace_id: str, assertion_ids: list[str]) -> list[str]:
        """Archive assertions on one trace and return the archived ids.

        Deprecated: use ``client.assertions.archive`` with the scenario's id. A
        trace id keeps working for now.
        """
        result = self._http_client.request(
            _trace_assertions_path(trace_id, "/archive"),
            {"assertionIds": assertion_ids},
        )
        return result["archived"]

    def get_property_values(self, trace_id: str) -> list[TracePropertyValue]:
        """Read every property value saved on one trace.

        A value saved on the trace a scenario run came from is not returned for the
        run's trace: each trace carries only its own values.
        """
        result = self._http_client.get(_trace_property_values_path(trace_id))
        return list(result["values"])

    def save_property_values(
        self, trace_id: str, values: list[PropertyValueInput]
    ) -> list[TracePropertyValue]:
        """Save property values on one trace. Works like ``save_property_values_all`` for a single trace.

        Each entry names a property the trace's trace function already has and
        the value to record, where ``None`` removes the trace's value.
        """
        return self.save_property_values_all([{"traceId": trace_id, "values": values}])

    def save_property_values_all(
        self, updates: list[TracePropertyValuesUpdate]
    ) -> list[TracePropertyValue]:
        """Save property values on several traces in one request.

        Each update carries one trace's id and the values to record on it, each
        name at most once per trace. Every name must be a property the trace's
        trace function already has (define it with ``client.properties.save``);
        an unknown name is refused with a 400. A metric takes a finite number, a
        classification one of its options, and ``None`` removes the trace's
        value. A name not sent keeps its value.

        A request carries 1 to 500 traces, 1 to 50 values per trace, and 1000
        values in all. It saves everything or nothing: one refused entry raises
        ``requests.HTTPError`` and saves none of them. An empty list sends
        nothing and returns an empty list.

        Returns every value now on the traces in the request, after the save,
        including ones this request did not touch.
        """
        if not updates:
            return []
        result = self._http_client.request(PROPERTY_VALUES_PATH, {"updates": updates})
        return list(result["values"])

    def get_scenario(self, trace_id: str) -> Scenario:
        """Read the scenario built from a trace, in any creation state.

        After ``generate_scenario``, poll this until ``creationStatus`` is
        ``"created"`` or ``"error"``. Raises ``requests.HTTPError`` with a 404
        when the trace has no scenario at all.
        """
        result = self._http_client.get(_trace_scenario_path(trace_id))
        return result["scenario"]

    def generate_scenario(
        self,
        trace_id: str,
        *,
        regenerate: bool | None = None,
        force: bool | None = None,
    ) -> ScenarioGeneration:
        """Start building the scenario for a trace and return at once.

        Does not wait for the scenario: poll ``get_scenario`` until its
        ``creationStatus`` is ``"created"`` or ``"error"``. A trace that already
        has a scenario is left as it is, unless building it failed, which
        starts it again. Pass ``regenerate=True`` to build an existing scenario
        again: its name, description, trigger, data, and actual outcome are
        cleared and built over, and the organization's scenario callback, when
        one is set up, is asked again. Its categories, review status, labels,
        and assertions are kept, and asking while it is generating starts
        nothing more. Add ``force=True`` to ``regenerate=True`` to start over
        even while the scenario is generating or the scenario callback is
        still working on it (waiting for its answer, or it answered 202 less
        than a day ago), and ``force`` without ``regenerate`` is
        refused. The trace of a scenario run, a trace
        outside the organization, or a trace Bitfab cannot build a scenario for
        (not ``noah-agent-turn`` and no scenario callback) raises
        ``requests.HTTPError``. Adding a trace to a dataset starts the same
        build only when the organization has a scenario callback.
        """
        payload: dict[str, Any] = {}
        if regenerate is not None:
            payload["regenerate"] = regenerate
        if force is not None:
            payload["force"] = force
        result = self._http_client.request(
            f"{_trace_scenario_path(trace_id)}/generate", payload
        )
        return result["generation"]

    def save_scenario(
        self,
        trace_id: str,
        *,
        name: str | None = None,
        description: str | None = None,
        trigger: ScenarioTrigger | None = None,
        data: SaveScenarioData | None = None,
        append_data: ScenarioDataAppend | None = None,
        actual_outcome: ScenarioActualOutcome
        | _ActualOutcomeUnset
        | None = _ACTUAL_OUTCOME_UNSET,
        records: list[ScenarioRecordInput] | None = None,
        sources: ScenarioDataSources | None = None,
    ) -> Scenario:
        """Update the scenario built from a trace and return the saved scenario.

        ``name``, ``description``, ``trigger``, and ``data`` each replace the
        saved value whole, and leaving one out keeps it. ``name`` and
        ``description`` say only the situation the run starts in, never what
        the agent did or should do. ``append_data`` adds
        history entries and missing items after the saved ones. Passing both
        ``data`` and ``append_data`` raises ``ValueError``.

        ``actual_outcome`` is what one run actually did. Passing it replaces the
        saved value whole, passing ``None`` clears it, and leaving it out keeps
        it. It may be the only field sent.

        ``records`` replaces the scenario's records whole. Bitfab looks for
        each record's ``quote``, or failing that its ``text``, in the run's
        spans and saves the span it shows up in. Records are sent on their
        own, with only ``sources`` beside them, and passing any other field
        with them raises ``ValueError``. An empty list clears the records. A
        non-empty list is refused while the scenario's trigger is empty.
        ``sources`` says where the records came from, and leaving it out
        clears the saved sources. Passing ``sources`` without ``records``
        raises ``ValueError``.

        Sending nothing raises ``ValueError`` before any request. A trace with
        no scenario raises ``requests.HTTPError`` with a 404.
        """
        payload = _scenario_payload(
            name,
            description,
            trigger,
            data,
            append_data,
            actual_outcome,
            records,
            sources,
        )
        result = self._http_client.request(_trace_scenario_path(trace_id), payload)
        return result["scenario"]
