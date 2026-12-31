"""Sample parts as `POST /v1/runs/{id}/samples/batch` takes them (twin: app/runs/samples): the body's lists checked
against the contract (`probe.generated.samples`), turns and tool definitions fitted to it, turns scrubbed, the 4 KiB
log tail and 1 MiB log cap, the failure reason's one line, the sampling settings, and the send-time gates (D7)."""

from __future__ import annotations

import json
import math
import numbers
import os
import threading
import time
from collections.abc import Callable, Mapping
from typing import Any

from pydantic import BaseModel, ValidationError

from probe.generated.units import BYTES_PER_KIB, BYTES_PER_MIB

from ....foundation.compat.compat import StrEnum
from ....foundation.safe_warn import safe_warn as _diagnostics
from ... import errors
from .scrub import scrub_arguments, scrub_content
from ...values.unstorable import ESCAPE as NUL_ESCAPE
from ...values.unstorable import NUL
from ....generated.samples import (
    MAX_ACTIVITY_CHARS,
    MAX_FAILURE_REASON_CHARS,
    PartRole,
    CommitIn,
    GroupIn,
    LiveTurnIn,
    PlanIn,
    SamplePartIn,
    SamplingSettings,
    SealIn,
    TaskIn,
    WeightVersionIn,
)
from ....generated.samples.capture import MAX_REFUSAL_CHARS, CaptureField
from ....generated.samples.part import FIELD_OWNERS, find_foreign_fields, is_empty_reread
from ....generated.samples.samples import MAX_EXTRAS_BYTES, to_context_limit
from ....generated.samples.task import MAX_TASK_DESCRIPTION_CHARS, MAX_TASK_NAME_CHARS
from .dataset_row import DATASET_NAME_FEATURE, gate_dataset_name
from .rollout import FILES_TO_LINK_FEATURE, gate_files_to_link
from .tokens import TOKEN_COUNT_FEATURE, gate_token_count
from ....generated.samples.turns import MAX_TOOL_DESCRIPTION_CHARS, MAX_TOOL_NAME_CHARS, MAX_TOOLS, MAX_TOOLS_BYTES
from ....generated.text import to_valid_text


class BatchList(StrEnum):
    """The lists a samples batch body carries (`SampleBatchIn`); the drain concatenates each when
    it merges ops. `plan` is one object, not a list: ops with different plans never merge."""

    TASKS = "tasks"
    SAMPLES = "samples"
    GROUPS = "groups"
    SEALS = "seals"
    COMMITS = "commits"
    WEIGHTS = "weights"
    LIVE_TURNS = "live_turns"


#: Each list's item, as the contract shapes it: every item is checked here before it is journaled,
#: so a part sending a field its role does not own is dropped alone, never 422s its whole batch.
ITEM_MODELS: dict[BatchList, type[BaseModel]] = {
    BatchList.TASKS: TaskIn,
    BatchList.SAMPLES: SamplePartIn,
    BatchList.GROUPS: GroupIn,
    BatchList.SEALS: SealIn,
    BatchList.COMMITS: CommitIn,
    BatchList.WEIGHTS: WeightVersionIn,
    BatchList.LIVE_TURNS: LiveTurnIn,
}
#: The batch's one plan-change object (`PlanIn`).
PLAN_FIELD = "plan"
PLAN_FIELDS = tuple(PlanIn.model_fields)


#: One item's JSON at most: the server splits an op into 900 KiB messages and refuses the whole op (413) over one item
#: that alone does not fit (`app/runs/telemetry/ingest_queue/messages.py`), less room for the message's envelope.
ITEM_MAX_BYTES = 896 * BYTES_PER_KIB
#: What a part never goes without: which sample it is and where it counts (D20).
PART_IDENTITY = frozenset({"key", "role", "seal_step", "task_key", "attempt_kind"})


class ItemTooLarge(ValueError):
    """An item over `ITEM_MAX_BYTES` even without the fields it may lose."""


def to_wire_item(name: BatchList, item: Mapping[str, Any]) -> tuple[dict, BaseModel]:
    """``item`` checked against its contract model; its JSON as sent (only the fields set) and the
    model. Every list but samples (made valid in `prepare`) gets `to_storable_text` first (D19). Raises the model's
    ValidationError."""
    if name != BatchList.SAMPLES:
        item = to_storable_text(item)
    model = ITEM_MODELS[name].model_validate(item)
    return model.model_dump(mode="json", exclude_unset=True), model


def fit_part(item: Mapping[str, Any]) -> tuple[dict, BaseModel, list[str], dict[str, str]]:
    """A sample part as sent. One that fails its check goes without the turn capture fields first (A3), then without
    each other field the check names (D20, C-7: a NaN metric costs that metric, never the reward); one past
    `ITEM_MAX_BYTES` goes without its biggest fields (App-413). Returns (wire, model, turn capture names taken off,
    {field left out: why}); raises the first error (`ItemTooLarge` for the size alone) when it cannot go even so."""
    trial = dict(item)
    stripped: list[str] = []
    left_out: dict[str, str] = {}
    checked = _check_part(trial)
    if isinstance(checked, ValidationError):
        first = checked
        stripped = strip_turn_capture(trial)
        checked = _check_part(trial) if stripped else first
        if isinstance(checked, ValidationError):
            names = _drop_bad_fields(trial, checked)
            _add_dropped_note(trial, names)
            checked = _check_part(trial) if names else first
            if isinstance(checked, ValidationError):
                raise first from None
            left_out = dict.fromkeys(names, MISFIT_WHY)
    wire, model = checked
    foreign = [name for name in getattr(model, "stripped_fields", ()) if trial.pop(name, None) is not None]
    if foreign:  # a field its role does not own: the contract took it off (D20); named, noted and counted as before
        _add_dropped_note(trial, foreign)
        rechecked = _check_part(trial)
        wire, model = checked if isinstance(rechecked, ValidationError) else rechecked
        left_out.update(dict.fromkeys(foreign, MISFIT_WHY))
    if measure_bytes(wire) > ITEM_MAX_BYTES:
        wire, model = _fit_part_size(wire, left_out)
    return wire, model, stripped, left_out


#: Why a field was left out, the same words for the same cause (D34).
MISFIT_WHY = "it did not fit the sample contract"
OVERSIZE_WHY = "the part was over the 900 KiB item cap"
#: Dict fields whose one bad entry goes alone (`metrics.acc`), never the whole field.
_KEYED_FIELDS = frozenset({"metrics", "reward_parts"})


def _check_part(part: Mapping[str, Any]) -> tuple[dict, BaseModel] | ValidationError:
    try:
        return to_wire_item(BatchList.SAMPLES, part)
    except ValidationError as exc:
        return exc


def _drop_bad_fields(part: dict, error: ValidationError) -> list[str]:
    """Take each field the check named off ``part`` (in place; a part-wide error: the fields its role may not send),
    never what says which sample it is; the names taken (`metrics.acc` for one entry of a keyed field)."""
    names: list[str] = []
    for found in error.errors():
        loc = found.get("loc") or ()
        if not loc:
            names += [name for name in _get_foreign_fields(part) if part.pop(name, None) is not None]
            continue
        field = loc[0]
        if not isinstance(field, str) or field in PART_IDENTITY or field not in part:
            continue
        value = part[field]
        if field in _KEYED_FIELDS and len(loc) > 1 and isinstance(value, Mapping) and loc[1] in value:
            part[field] = {key: entry for key, entry in value.items() if key != loc[1]}
            names.append(f"{field}.{loc[1]}")
        else:
            del part[field]
            names.append(field)
    return names


def _get_foreign_fields(part: Mapping[str, Any]) -> list[str]:
    try:
        role = PartRole(part.get("role"))
    except ValueError:
        return []
    fields = {name: value for name, value in part.items() if name not in PART_IDENTITY}
    return find_foreign_fields(role, fields)


def _fit_part_size(wire: dict, left_out: dict[str, str]) -> tuple[dict, BaseModel]:
    """``wire`` without its biggest fields until it fits `ITEM_MAX_BYTES` (each named in ``left_out``)."""
    trial = dict(wire)
    by_size = sorted(((measure_bytes(value), name) for name, value in trial.items() if name not in PART_IDENTITY),
                     reverse=True)  # fmt: skip
    names: list[str] = []
    for _size, name in by_size:
        if measure_bytes(trial) <= ITEM_MAX_BYTES - 4096:  # room for the note
            break
        del trial[name]
        names.append(name)
    _add_dropped_note(trial, names)
    checked = _check_part(trial)
    if isinstance(checked, ValidationError) or measure_bytes(checked[0]) > ITEM_MAX_BYTES:
        raise ItemTooLarge(f"a sample part over {ITEM_MAX_BYTES:,} bytes")
    left_out.update(dict.fromkeys(names, OVERSIZE_WHY))
    return checked


def _add_dropped_note(part: dict, names: list[str]) -> None:
    """Name the fields left out in the part's `extras.fields_dropped` when its role owns extras and it fits; the
    caller's own extras come first (a `fields_dropped` of theirs is never overwritten)."""
    extras = part.get("extras")
    if not names or part.get("role") not in FIELD_OWNERS["extras"] or not isinstance(extras, (Mapping, type(None))):
        return
    if extras and "fields_dropped" in extras:
        return
    noted = {**(extras or {}), "fields_dropped": sorted(names)}
    if len(json.dumps(noted, default=str).encode("utf-8")) <= MAX_EXTRAS_BYTES:
        part["extras"] = noted


def fit_seal(seal: dict) -> tuple[dict, int]:
    """A seal under `ITEM_MAX_BYTES`: its first bundles that fit (about 9,000), and how many were left off."""
    size = measure_bytes(seal)
    bundles = list(seal.get("bundles") or ())
    kept = len(bundles)
    while size > ITEM_MAX_BYTES and kept:
        kept -= 1
        size -= measure_bytes(bundles[kept]) + 2  # ", " between items
    return ({**seal, "bundles": bundles[:kept]}, len(bundles) - kept) if kept < len(bundles) else (seal, 0)


def find_final_seal(part: Any, role: str | None, step: int | None) -> tuple[int, str] | None:
    """(seal step, key) of a part that never passed its check, when it is final (`SamplePartIn.is_final`, read off its
    fields unchecked), so its step's seal still counts it (C-2); else None. ``step``: the caller's, else the part's."""
    try:  # the part already failed: any field may be junk, and this is called while handling that failure
        fields = {"role": role, **to_plain(part)}
        found_role = PartRole(fields["role"])
        step = next((value for value in (step, fields.get("seal_step"), get_default_seal_step(fields))
                     if value is not None), None)  # fmt: skip
        if not isinstance(step, int) or step < 0 or fields.get("key") is None:
            return None
        known = {name: value for name, value in fields.items() if name in SamplePartIn.model_fields}
        is_final = SamplePartIn.model_construct(**{**known, "role": found_role}).is_final
    except Exception:  # noqa: BLE001 -- unreadable: not counted in a seal, still counted on run.losses
        return None
    return (step, str(fields["key"])) if is_final else None


def is_judged_by_mark(item: Mapping[str, Any]) -> bool:
    """A sample part with a reward and no verdict of its own: the run's pass mark judges it."""
    return item.get("reward") is not None and item.get("passed") is None


def to_wire_plan(plan: Mapping[str, Any]) -> dict:
    """A plan change checked against `PlanIn`: only the fields given, its text storable (D19)."""
    return PlanIn.model_validate(to_storable_text(dict(plan))).model_dump(mode="json", exclude_unset=True)


#: Text a row holds inline; longer goes whole to R2 as a blob (D2).
MAX_INLINE_TEXT_BYTES = 64 * BYTES_PER_KIB
#: The log tail kept on the row.
MAX_LOG_TAIL_BYTES = 4 * BYTES_PER_KIB
#: One sample's full log in its bundle, keeping the tail (§3.3b).
MAX_LOG_BYTES = BYTES_PER_MIB
MAX_ERROR_MESSAGE_CHARS = 1024

#: Task fields a generator sample may carry; the SDK lifts them into one `tasks` item per task.
TASK_FIELDS = ("prompt", "label", "dataset", "reward_max", "name", "description", "family")
#: The task's readable label (`integrations/task_label/`) and its family: alone on a part they never start a task
#: delivery.
TASK_LABEL_FIELDS = ("name", "description", "family")


def clean_task_name(value: Any) -> str | None:
    """A task name as `TaskIn` takes it: one line (all whitespace collapsed) of ≤256 chars; None for a value that is
    not text or is empty."""
    if not isinstance(value, str):
        return None
    return " ".join(value.split())[:MAX_TASK_NAME_CHARS].rstrip() or None


def clean_task_description(value: Any) -> str | None:
    """A task description as `TaskIn` takes it: ≤4,000 chars, trimmed; None for a value that is not text or is empty."""
    if not isinstance(value, str):
        return None
    return value.strip()[:MAX_TASK_DESCRIPTION_CHARS].rstrip() or None


#: Each label field's cleaner: run on the text as sent (NULs already escaped), so a bad label never fails its task's
#: `TaskIn` check, which would drop the task and its prompt for the rest of the process.
TASK_LABEL_CLEANERS = {"name": clean_task_name, "description": clean_task_description, "family": clean_task_name}

#: SDK-only input names, never sent as such: the full log, the per-token arrays.
LOG_INPUTS = ("log_text",)
TOKEN_INPUTS = {"tokens": "token_arrays", "trainer_tokens": "trainer_token_arrays"}


def to_plain(value: Any) -> dict:
    """A sample given as a dict or a pydantic model, as a plain dict with no None fields."""
    if isinstance(value, Mapping):
        part = {key: item for key, item in value.items() if item is not None}
    elif callable(dump := getattr(value, "model_dump", None)):
        part = dump(mode="json", exclude_none=True)
    else:
        raise TypeError(f"a sample is a dict or a model, not {type(value).__name__}")
    if "content" in part:
        # Convert typed parts before scrubbing. A JSON null is a value, even in a typed sample.
        part["content"] = _to_plain(getattr(value, "content", part["content"]), should_keep_nulls=True)
    return part


def cut_tail(text: str, limit: int) -> tuple[str, bool]:
    """The last ``limit`` bytes of ``text`` (on a character boundary) and whether it was cut."""
    raw = text.encode("utf-8")
    if len(raw) <= limit:
        return text, False
    return raw[-limit:].decode("utf-8", errors="ignore"), True


#: The contract's caps on a turn's names (`Message`, `MessageToolCall`, `TurnToolCall`, `TrialFile`), in characters.
MAX_ROLE_CHARS = 64
MAX_NAME_CHARS = 256
MAX_FILE_PATH_CHARS = 1024
MAX_TOOL_ERROR_CHARS = 1024
#: The contract's cap on `TurnFailure.detail`; a longer one would cost the whole sample.
MAX_FAILURE_DETAIL_CHARS = 1024


def fit_turns(turns: list) -> list:
    """``turns`` (copies) in the contract's shape where a framework's own shape differs: OpenAI tool calls
    (`{type, function: {name, arguments}}`, arguments a dict or text) made flat `MessageToolCall`s, ids and names cut
    to 256 characters, a role to 64, a reasoning that is not text dropped. A cut is a plain prefix, so a call's id and
    the tool message naming it are cut alike. Before this a raw OpenAI message cost its whole sample (A3). A typed turn
    (or a typed message, call or failure inside one) becomes plain data first, so the scrubber reads every field of it."""
    return [_fit_turn(_to_plain(turn)) for turn in turns]


def _to_plain(value: Any, *, should_keep_nulls: bool = False) -> Any:
    """`value` with every pydantic model in it dumped to JSON data; dicts copied, tuples and lists made lists (the
    scrubber walks lists), anything else kept."""
    if isinstance(value, BaseModel):
        return value.model_dump(mode="json", exclude_none=not should_keep_nulls, exclude_unset=should_keep_nulls)
    if isinstance(value, Mapping):
        return {key: _to_plain(item, should_keep_nulls=should_keep_nulls) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_to_plain(item, should_keep_nulls=should_keep_nulls) for item in value]
    return value


def _fit_turn(turn: Any) -> Any:
    if not isinstance(turn, Mapping):
        return turn
    fitted = dict(turn)
    if isinstance(fitted.get("messages"), list):
        fitted["messages"] = [_fit_message(message) for message in fitted["messages"]]
    if isinstance(fitted.get("tool_calls"), list):
        fitted["tool_calls"] = [_fit_names(dict(call), ("id", "name")) if isinstance(call, Mapping) else call
                                for call in fitted["tool_calls"]]  # fmt: skip
    return fitted


def _fit_message(message: Any) -> Any:
    if not isinstance(message, Mapping):
        return message
    fitted = _fit_names(dict(message), ("name", "tool_call_id"))
    if isinstance(fitted.get("role"), str):
        fitted["role"] = fitted["role"][:MAX_ROLE_CHARS]
    if "reasoning" in fitted and not isinstance(fitted["reasoning"], str):
        fitted.pop("reasoning")
    calls = fitted.get("tool_calls")
    if calls is not None:
        fitted["tool_calls"] = [call for call in map(to_message_tool_call, calls) if call is not None] \
            if isinstance(calls, list) else []  # fmt: skip
        if not fitted["tool_calls"]:
            fitted.pop("tool_calls")
    return fitted


def to_message_tool_call(item: Any) -> dict | None:
    """One tool call (OpenAI's `{id, type, function: {name, arguments}}`, or flat `{id, name, arguments}`, a dict or
    an object) as a `MessageToolCall`: arguments as JSON text, never re-serialized when they arrived as text; None
    with neither a name nor an id. A call with an id and no name is kept (`name=""`): a call the framework's parser
    dropped (verl's hermes on invalid JSON), recorded failed rather than lost."""
    function = _get_field(item, "function") or item
    name = _get_field(function, "name")
    call_id = _get_field(item, "id")
    has_id = isinstance(call_id, str) and bool(call_id)
    if not isinstance(name, str) or not (name or has_id):
        return None
    arguments = _get_field(function, "arguments")
    if not isinstance(arguments, str):
        arguments = "" if arguments is None else json.dumps(arguments, ensure_ascii=False, default=str)
    call: dict[str, Any] = {"name": name[:MAX_NAME_CHARS], "arguments": arguments}
    if has_id:
        call["id"] = call_id[:MAX_NAME_CHARS]
    provider_id = _get_field(item, "provider_id")
    if isinstance(provider_id, str) and provider_id:  # the sender's own id, when it differs from `id`
        call["provider_id"] = provider_id[:MAX_NAME_CHARS]
    if isinstance(arguments_type := _get_field(item, "arguments_type"), str):
        call["arguments_type"] = arguments_type
    return call


def fit_tools(part: dict) -> None:
    """The part's `tools` (OpenAI's `{type, function: {name, description, parameters}}`, flat, or Anthropic's
    `input_schema`; dicts or objects) as `ToolDefinition`s: the first `MAX_TOOLS`, then, past `MAX_TOOLS_BYTES`, the
    last tools' parameters dropped, then the last tools; off the part when none is left. A cut, never a refused part.
    Each tool is measured once (a list's JSON is its items' plus `[]` and a `, ` between each), so a huge schema costs
    one dump, not one per cut."""
    if "tools" not in part:
        return
    found = part.pop("tools")
    tools = [tool for tool in map(to_tool_definition, found if isinstance(found, (list, tuple)) else ())
             if tool is not None][:MAX_TOOLS]  # fmt: skip
    sizes = [measure_bytes(tool) for tool in tools]
    total = sum(sizes) + 2 * len(tools)  # `[]`, plus `, ` between each
    for index in range(len(tools) - 1, -1, -1):
        if total <= MAX_TOOLS_BYTES:
            break
        if tools[index].pop("parameters", None) is not None:
            total -= sizes[index]
            sizes[index] = measure_bytes(tools[index])
            total += sizes[index]
    while tools and total > MAX_TOOLS_BYTES:
        tools.pop()
        total -= sizes.pop() + 2
    if tools:
        part["tools"] = tools


def to_tool_definition(item: Any) -> dict | None:
    """One offered tool as a `ToolDefinition`; None without a name. Parameters that are not plain finite JSON (a
    NaN, a cycle) are left out rather than costing the part."""
    function = _get_field(item, "function") or item
    name = _get_field(function, "name")
    if not isinstance(name, str) or not name:
        return None
    tool: dict[str, Any] = {"name": name[:MAX_TOOL_NAME_CHARS]}
    description = _get_field(function, "description")
    if isinstance(description, str) and description:
        tool["description"] = description[:MAX_TOOL_DESCRIPTION_CHARS]
    parameters = _get_field(function, "parameters") or _get_field(function, "input_schema")
    if hasattr(parameters, "model_dump"):
        parameters = parameters.model_dump()
    if isinstance(parameters, Mapping):
        try:
            tool["parameters"] = json.loads(json.dumps(parameters, default=str, allow_nan=False))
        except (TypeError, ValueError, RecursionError):
            pass
    return tool


def fit_trial_file(found: Mapping[str, Any]) -> dict:
    """A rollout's file as a `TrialFile` fits it: its path cut to 1,024 characters, its role to 64."""
    fitted = dict(found)
    if isinstance(fitted.get("path"), str):
        fitted["path"] = fitted["path"][:MAX_FILE_PATH_CHARS]
    if isinstance(fitted.get("role"), str):
        fitted["role"] = fitted["role"][:MAX_ROLE_CHARS]
    return fitted


def _fit_names(fields: dict, names: tuple[str, ...]) -> dict:
    for name in names:
        if isinstance(fields.get(name), str):
            fields[name] = fields[name][:MAX_NAME_CHARS]
    return fields


def _get_field(target: Any, name: str) -> Any:
    return target.get(name) if isinstance(target, Mapping) else getattr(target, name, None)


def scrub_part(part: dict, scrub) -> dict:
    """Logs, the error line, the failure reason and every turn's message text, reasoning, tool-call arguments, tool-run errors and failure detail through
    the scrubber (``scrub``: str -> str), before anything is journaled: tool output can carry keys. The turns
    are copied first: the caller's own objects are never rewritten. A scrubbed tail is cut to
    4 KiB again (a redaction marker can be longer than the key it replaced)."""
    for name in ("log_text", "log_tail", "error_message", "failure_reason"):
        if isinstance(part.get(name), str):
            part[name] = scrub(part[name])
    if isinstance(part.get("log_tail"), str):
        part["log_tail"] = cut_tail(part["log_tail"], MAX_LOG_TAIL_BYTES)[0]
    if isinstance(part.get("content"), Mapping):
        part["content"] = scrub_content(part["content"], scrub)
    turns = part.get("turns")
    if isinstance(turns, list):
        part["turns"] = [_scrub_turn(turn, scrub) for turn in turns]
    return part


def _scrub_turn(turn: Any, scrub) -> Any:
    if not isinstance(turn, Mapping):
        return turn
    copied = dict(turn)
    messages = copied.get("messages")
    if isinstance(messages, list):
        copied["messages"] = [_scrub_message(message, scrub) for message in messages]
    runs = copied.get("tool_calls")
    if isinstance(runs, list):
        copied["tool_calls"] = [
            {**run, "error": " ".join(scrub(run["error"]).split())[:MAX_TOOL_ERROR_CHARS]}
            if isinstance(run, Mapping) and isinstance(run.get("error"), str)
            else run
            for run in runs
        ]
    failure = copied.get("failure")
    if isinstance(failure, Mapping) and isinstance(failure.get("detail"), str):
        copied["failure"] = {**failure, "detail": " ".join(scrub(failure["detail"]).split())[:MAX_FAILURE_DETAIL_CHARS]}
    return copied


def _scrub_message(message: Any, scrub) -> Any:
    """A message's content and reasoning through the scrubber, and each tool call's arguments by value."""
    if not isinstance(message, Mapping):
        return message
    copied = dict(message)
    for name in ("content", "reasoning"):
        if isinstance(copied.get(name), str):
            copied[name] = scrub(copied[name])
    calls = copied.get("tool_calls")
    if isinstance(calls, list):
        copied["tool_calls"] = [
            {**call, "arguments": scrub_arguments(call["arguments"], scrub)}
            if isinstance(call, Mapping) and isinstance(call.get("arguments"), str)
            else call
            for call in calls
        ]
    return copied


#: The turn fields an older server would drop with a 2xx (`samples_turn_capture`, D7), by where they sit.
TURN_CAPTURE_FIELDS = ("Sample.turns_source", "Message.tool_calls", "Message.reasoning", "TurnToolCall.id")
#: The plan's field an older server would drop the same way.
PLAN_CAPTURE_FIELD = "PlanIn.unsupported"
#: The server feature that stores them (D7).
TURN_CAPTURE_FEATURE = "samples_turn_capture"


def strip_turn_capture(part: dict) -> list[str]:
    """Take the fields an older server would drop silently off ``part`` (in place, on the part's own copies);
    the ones it held (`TURN_CAPTURE_FIELDS` names), so the caller can say what was not stored."""
    found: set[str] = set()
    if part.pop("turns_source", None) is not None:
        found.add("Sample.turns_source")
    turns = part.get("turns")
    if not isinstance(turns, list):
        return [name for name in TURN_CAPTURE_FIELDS if name in found]
    stripped = []
    for turn in turns:
        if not isinstance(turn, Mapping):
            stripped.append(turn)
            continue
        turn = dict(turn)
        messages = []
        for message in turn.get("messages") or ():
            if isinstance(message, Mapping):
                message = dict(message)
                if message.pop("tool_calls", None):
                    found.add("Message.tool_calls")
                if message.pop("reasoning", None) is not None:
                    found.add("Message.reasoning")
            messages.append(message)
        if "messages" in turn:
            turn["messages"] = messages
        calls = []
        for call in turn.get("tool_calls") or ():
            if isinstance(call, Mapping) and "id" in call:
                call = {key: value for key, value in call.items() if key != "id"}
                found.add("TurnToolCall.id")
            calls.append(call)
        if "tool_calls" in turn:
            turn["tool_calls"] = calls
        stripped.append(turn)
    part["turns"] = stripped
    return [name for name in TURN_CAPTURE_FIELDS if name in found]


#: Asked of a server declaring `RESEND_UNKNOWN_FEATURE` (App-skew): a sample batch holding a field it does not know is
#: refused whole with a 503 naming them (`UNKNOWN_FIELDS_CODE`), nothing stored, so the outbox sends it again once a
#: server that knows them answers (a rolling deploy). From the `MAX_RESEND_ATTEMPTS`th send on it goes without: stored
#: minus those fields, as before, never dead-lettered (the transient budget allows 50).
RESEND_UNKNOWN_HEADER = "X-Probe-Resend-Unknown"
RESEND_UNKNOWN_FEATURE = "samples_resend_unknown"
UNKNOWN_FIELDS_CODE = "unknown_fields"
MAX_RESEND_ATTEMPTS = 3
#: Per base URL: the server's features as last asked (`is_turn_capture_stored`), until when that answer holds.
_FEATURES_KNOWN: dict[str, tuple[frozenset, float]] = {}


def get_resend_headers(client: Any, attempts: int) -> dict[str, str]:
    """`RESEND_UNKNOWN_HEADER` for a sample batch's send number ``attempts`` (0: the first): only to a server already
    known to declare `RESEND_UNKNOWN_FEATURE` (never asked here), so a new SDK against an old server sends as today."""
    if attempts >= MAX_RESEND_ATTEMPTS:
        return {}
    features = getattr(client, "_server_features_cache", None)
    if not isinstance(features, frozenset):
        known = _FEATURES_KNOWN.get(_get_base_url(client))
        features = known[0] if known is not None and time.monotonic() < known[1] else frozenset()
    return {RESEND_UNKNOWN_HEADER: "1"} if RESEND_UNKNOWN_FEATURE in features else {}


def is_unknown_fields_refusal(exc: BaseException) -> bool:
    """A batch the server refused only for fields it does not know yet (`get_resend_headers`): about this write."""
    detail = getattr(exc, "detail", None)
    return getattr(exc, "status", None) == 503 and isinstance(detail, dict) and detail.get("code") == UNKNOWN_FIELDS_CODE


#: Per base URL: (whether the server stores the turn capture fields, until when that answer holds). A drain builds
#: its clients per pass, so their own feature cache would ask on every pass.
_TURN_CAPTURE_KNOWN: dict[str, tuple[bool, float]] = {}
#: How long an answer holds; a failed ask is remembered (as "send them") for the shorter time.
_KNOWN_FOR_S = 600.0
_FAILED_ASK_FOR_S = 60.0
_WARNED_FIELDS: set[str] = set()
_WARNED_LOCK = threading.Lock()


#: A `reread` part's task and episode (harbor-turns-durable D14): a server before PR13 refuses the whole batch over one
#: (its reread owned turns only), so they go only to a server declaring `REREAD_TASK_FEATURE` (D33).
REREAD_TASK_FIELDS = ("task_key", "scenario", "episode_key")
REREAD_TASK_FEATURE = "samples_reread_task"
#: A `reread` part's `content`, for a sample saved without it: an older server strips it (`gate_reread`).
REREAD_CONTENT_FEATURE = "samples_reread_content"
#: A task's `family` (episodes task-first C7): an older server drops it, so it goes only to one declaring this.
TASK_FAMILY_FEATURE = "samples_task_family"


#: A rollout's training pass and producer time (episodes C1/C11): only to a server declaring `DATA_EPOCH_FEATURE`.
DATA_EPOCH_FIELDS = ("data_epoch", "timestamp")
DATA_EPOCH_FEATURE = "samples_data_epoch"
_BATCH_HEADER = frozenset({"producer", "write_epoch", "session_id", "samples"})  # a batch's fields that are not items


def gate_samples(client: Any, body: dict) -> dict:
    """The send-time gate (`OP_HANDLERS["samples_gate"]`): each `gate_*`, minus the reread parts they emptied."""
    gated = gate_turn_capture(client, gate_data_epoch(client, gate_task_family(client, gate_reread(client, body))))
    gated = gate_dataset_name(gated, lambda: _is_declared(client, DATASET_NAME_FEATURE))
    gated = gate_token_count(gated, lambda: _is_declared(client, TOKEN_COUNT_FEATURE))
    return drop_emptied_rereads(body, gate_files_to_link(gated, lambda: _is_declared(client, FILES_TO_LINK_FEATURE)))




def gate_task_family(client: Any, body: dict) -> dict:
    """At SEND time: a body whose tasks name their `family` only to a server declaring `samples_task_family`; else it
    comes off a copy (the rest of each task goes). A body without one never asks; a failed ask raises a transient
    error, as `gate_reread`'s (the task is sent once, so a stripped family is lost for good)."""
    tasks = body.get(BatchList.TASKS)
    if (not isinstance(tasks, list) or not any(isinstance(task, Mapping) and "family" in task for task in tasks)
            or _is_declared(client, TASK_FAMILY_FEATURE)):  # fmt: skip
        return body
    return {**body, BatchList.TASKS: [{name: value for name, value in task.items() if name != "family"}
                                      if isinstance(task, Mapping) else task for task in tasks]}  # fmt: skip


def drop_emptied_rereads(sent: dict, gated: dict) -> dict:
    """``gated`` without the reread parts its gates emptied: a `{key, role}` reread would hide an earlier one's turns
    and task. A batch left with no item waits (a transient error), never sent empty (a 422)."""
    parts, sent_parts = gated.get("samples"), sent.get("samples")
    if gated is sent or not isinstance(parts, list) or not isinstance(sent_parts, list):
        return gated
    samples = [part for part, original in zip(parts, sent_parts, strict=True) if part == original
               or not (isinstance(part, Mapping) and is_empty_reread(part.get("role"), part))]
    if len(samples) == len(parts):
        return gated
    if not samples and all(value in (None, []) for name, value in gated.items() if name not in _BATCH_HEADER):
        raise errors.TransportError("these reread parts wait for a Probe server that stores what they hold")
    return {**gated, "samples": samples}


def gate_data_epoch(client: Any, body: dict) -> dict:
    """At SEND time: `DATA_EPOCH_FIELDS` only to a server declaring them, else off a copy. A body without them never
    asks; a failed ask raises a transient error, as `gate_reread`'s does (stripped, they would be lost)."""
    samples = body.get("samples")
    if (not isinstance(samples, list) or not any(map(_has_data_epoch, samples))
            or _is_declared(client, DATA_EPOCH_FEATURE)):  # fmt: skip
        return body
    return {**body, "samples": [{name: value for name, value in part.items() if name not in DATA_EPOCH_FIELDS}
                                if _has_data_epoch(part) else part for part in samples]}


def _has_data_epoch(part: Any) -> bool:
    return isinstance(part, Mapping) and any(name in part for name in DATA_EPOCH_FIELDS)


def gate_reread(client: Any, body: dict) -> dict:
    """At SEND time: a `/samples/batch` body whose reread parts name their task or content only to a server declaring
    each; else they come off a copy (the turns still go). A body without them never asks. A failed ask raises a
    transient error: the batch stays queued with its fields until Probe answers (outbox T9.21, O9), never sent
    without them to a server that stores them. Content left off warns once: it is what that part was sent to say."""
    for feature, names in ((REREAD_TASK_FEATURE, REREAD_TASK_FIELDS), (REREAD_CONTENT_FEATURE, ("content",))):
        samples = body.get("samples")
        if (not isinstance(samples, list) or not any(_is_reread_naming(part, names) for part in samples)
                or _is_declared(client, feature)):  # fmt: skip
            continue
        body = {**body, "samples": [{name: value for name, value in part.items() if name not in names}
                                    if _is_reread_naming(part, names) else part for part in samples]}
        if feature == REREAD_CONTENT_FEATURE:
            _warn_reread_content()
    return body


def _warn_reread_content() -> None:
    with _WARNED_LOCK:
        if REREAD_CONTENT_FEATURE in _WARNED_FIELDS:
            return
        _WARNED_FIELDS.add(REREAD_CONTENT_FEATURE)
    _diagnostics.warn(
        f"probe: this Probe server cannot add `content` to a saved sample yet (feature {REREAD_CONTENT_FEATURE}), so "
        "it was not sent and those samples still show as before. Upgrade the server, then send it again."
    )


def _is_reread_naming(part: Any, names: tuple[str, ...]) -> bool:
    return isinstance(part, Mapping) and part.get("role") == "reread" and any(name in part for name in names)


def _is_declared(client: Any, feature: str) -> bool:
    """Whether ``client``'s server declares ``feature``: its feature cache, else this process's answer for its server,
    else asked once (`GET /v1/server/features`). A failed ask raises (`errors.RosError`), never remembered."""
    features = getattr(client, "_server_features_cache", None)
    if isinstance(features, frozenset):
        return feature in features
    base = _get_base_url(client)
    known = _FEATURES_KNOWN.get(base)
    if known is not None and time.monotonic() < known[1]:
        return feature in known[0]
    try:
        answer = bool(client.supports_feature(feature))
    except errors.RosError:
        raise  # the batch waits for the answer: sent stripped, what it strips is lost for good
    except Exception as exc:  # noqa: BLE001 -- an unreadable answer is no answer: transient, never a raise into log()
        raise errors.TransportError(f"Probe's server features could not be read ({type(exc).__name__})") from exc
    features = getattr(client, "_server_features_cache", None)
    if base and isinstance(features, frozenset):
        _FEATURES_KNOWN[base] = (features, time.monotonic() + _KNOWN_FOR_S)
    return answer


def gate_turn_capture(client: Any, body: dict) -> dict:
    """At SEND time (D7): a `/samples/batch` body as ``client``'s server stores it. Without `samples_turn_capture`
    the fields it would drop with a 2xx come off a copy (the rest of each sample goes) and one warning per field names
    them. A body without them never asks; a failed ask sends them (the server deploys first) and asks again after 60 s.
    The drain (`OP_HANDLERS["samples_gate"]`) and a direct send call it; `log()` never asks the network. A server
    already known to store them gets ``body`` itself, never copied or walked (every send of a long drain)."""
    if get_known_turn_capture(client) is True:
        return body
    samples = body.get("samples")
    stripped: list = []
    names: set[str] = set()
    for part in samples if isinstance(samples, list) else ():
        if isinstance(part, Mapping):
            part = dict(part)
            names.update(strip_turn_capture(part))
        stripped.append(part)
    plan = body.get("plan")
    has_plan_field = isinstance(plan, Mapping) and "unsupported" in plan
    if has_plan_field:
        names.add(PLAN_CAPTURE_FIELD)
    if not names or is_turn_capture_stored(client):
        return body
    gated = {**body, "samples": stripped} if isinstance(samples, list) else dict(body)
    if has_plan_field:
        gated["plan"] = {key: value for key, value in plan.items() if key != "unsupported"}
    warn_turn_capture(names, was_sent=True)
    return gated


def is_turn_capture_stored(client: Any) -> bool:
    """Whether ``client``'s server stores the turn capture fields: its own feature cache, else this process's answer
    for its server, else asked once (`GET /v1/server/features`). A failed ask is "yes", remembered 60 s."""
    known = get_known_turn_capture(client)
    if known is not None:
        return known
    base = _get_base_url(client)
    try:
        answer = bool(client.supports_feature(TURN_CAPTURE_FEATURE))
        hold_for = _KNOWN_FOR_S
    except Exception:  # noqa: BLE001 -- cannot ask: send them, as `run_config_merge` does
        answer, hold_for = True, _FAILED_ASK_FOR_S
    if base:
        _TURN_CAPTURE_KNOWN[base] = (answer, time.monotonic() + hold_for)
        features = getattr(client, "_server_features_cache", None)
        if isinstance(features, frozenset):  # the same answer, for `get_resend_headers`
            _FEATURES_KNOWN[base] = (features, time.monotonic() + hold_for)
    return answer


def get_known_turn_capture(client: Any) -> bool | None:
    """What this process already knows of ``client``'s server and `samples_turn_capture`, or None. Never asks."""
    cached = getattr(client, "_server_features_cache", None)
    if isinstance(cached, frozenset):
        return TURN_CAPTURE_FEATURE in cached
    known = _TURN_CAPTURE_KNOWN.get(_get_base_url(client))
    if known is not None and time.monotonic() < known[1]:
        return known[0]
    return None


def warn_turn_capture(names: set[str] | list[str], *, was_sent: bool) -> None:
    """Once per field and process: what an older server does not store (D7). ``was_sent``: they were taken off a body
    just sent; else `log()` saw a server known not to store them, and the send will take them off."""
    with _WARNED_LOCK:
        new = [name for name in (*TURN_CAPTURE_FIELDS, PLAN_CAPTURE_FIELD) if name in names and name not in _WARNED_FIELDS]
        _WARNED_FIELDS.update(new)
    if new:
        done = "they were left out of the samples sent" if was_sent else "they are left out when the samples are sent"
        _diagnostics.warn(
            f"probe: this Probe server does not store {', '.join(new)} yet (feature {TURN_CAPTURE_FEATURE}), so "
            f"{done}; the rest of each sample is stored. Upgrade the server to keep tool calls, reasoning and what a "
            "framework cannot capture."
        )


def _get_base_url(client: Any) -> str:
    return str(getattr(getattr(client, "settings", None), "base_url", "") or "")


def to_storable_text(value: Any) -> Any:
    """Every string in ``value`` (and every dict key) as a store takes it: NUL written as a literal `\\0` (the outbox
    refuses a whole op over one) and a lone surrogate as U+FFFD (`to_valid_text`, D19: the server's encoder 500s the
    whole op over one, and the SDK's own `.encode("utf-8")` drops the part)."""
    if isinstance(value, str):
        value = to_valid_text(value)
        return value.replace(NUL, NUL_ESCAPE) if NUL in value else value
    if isinstance(value, Mapping):
        return {to_valid_text(key) if isinstance(key, str) else key: to_storable_text(item)
                for key, item in value.items()}  # fmt: skip
    if isinstance(value, list):
        return [to_storable_text(item) for item in value]
    return value


def split_log(part: dict) -> str | None:
    """Take the full log off ``part`` (``log_text``, or ``log`` given as text): sets ``log_tail``
    when the caller set none and returns the log to bundle, capped at 1 MiB keeping the tail."""
    text = part.pop("log_text", None)
    if isinstance(part.get("log"), str):
        text = part.pop("log")
    if not isinstance(text, str) or not text:
        return None
    if "log_tail" not in part:
        part["log_tail"] = cut_tail(text, MAX_LOG_TAIL_BYTES)[0]
    return text


def cap_error_message(part: dict) -> None:
    """One line, at most 1,024 characters (the contract's cap)."""
    message = part.get("error_message")
    if isinstance(message, str):
        line = " ".join(message.split())
        part["error_message"] = line[:MAX_ERROR_MESSAGE_CHARS]


def to_failure_reason(value: Any) -> str | None:
    """A run's own reason a rollout failed as `Sample.failure_reason` keeps it: its first non-empty line, spaces
    collapsed, at most 200 characters; None for blank or not text (sent, a non-text reason would cost its part)."""
    if not isinstance(value, str):
        return None
    line = next((" ".join(line.split()) for line in value.splitlines() if line.strip()), "")
    return line[:MAX_FAILURE_REASON_CHARS].rstrip() or None


def cap_failure_reason(part: dict) -> None:
    """`failure_reason` as `to_failure_reason` keeps it; off the part when nothing is left."""
    if "failure_reason" in part:
        reason = to_failure_reason(part["failure_reason"])
        if reason is None:
            part.pop("failure_reason")
        else:
            part["failure_reason"] = reason


#: Each `SamplingSettings` field and the names engines give it (sglang `max_new_tokens`, OpenAI and vLLM
#: `max_tokens`; the context limit: vLLM and verl `max_model_len`, Miles `max_seq_len`, sglang `context_length`); the
#: first name present wins.
SAMPLING_NAMES = {
    "temperature": ("temperature",),
    "top_p": ("top_p",),
    "top_k": ("top_k",),
    "max_response_tokens": ("max_response_tokens", "max_new_tokens", "max_tokens"),
    "max_context_tokens": ("max_context_tokens", "max_model_len", "max_seq_len", "context_length"),
}
_INT_SETTINGS = frozenset({"top_k", "max_response_tokens", "max_context_tokens"})


def to_sampling_settings(settings: Any) -> dict | None:
    """How a rollout was sampled (a dict of engine sampling params, or a `SamplingSettings`) as the part's
    `sampling`: only these five settings, numbers only (a whole number for top_k and the two token limits); None when
    none is there. Other keys and values are left out, never refused: a refused part costs the whole sample."""
    if isinstance(settings, SamplingSettings):
        settings = settings.model_dump(exclude_none=True)
    if not isinstance(settings, Mapping):
        return None
    found: dict[str, Any] = {}
    for field, names in SAMPLING_NAMES.items():
        value = next((settings[name] for name in names if settings.get(name) is not None), None)
        number = _to_setting(value, is_int=field in _INT_SETTINGS)
        if field == "max_context_tokens":
            number = to_context_limit(number)
        if number is not None:
            found[field] = number
    return found or None


#: The largest whole-number setting kept (a signed 64-bit integer).
_MAX_INT_SETTING = 2**63 - 1


def _to_setting(value: Any, *, is_int: bool) -> float | int | None:
    """A finite number (numpy scalars too); a whole one within 64 bits for ``is_int``; else None."""
    if isinstance(value, bool) or not isinstance(value, numbers.Real):
        return None
    try:
        number = float(value)
    except (OverflowError, TypeError, ValueError):
        return None
    if not math.isfinite(number):
        return None
    if is_int:
        whole = int(value) if isinstance(value, numbers.Integral) else int(number) if number.is_integer() else None
        return whole if whole is not None and abs(whole) <= _MAX_INT_SETTING else None
    return number


def fit_sampling(part: dict) -> None:
    """The part's `sampling` as `to_sampling_settings` keeps it; off the part when nothing is left."""
    if "sampling" in part:
        settings = to_sampling_settings(part["sampling"])
        if settings is None:
            part.pop("sampling")
        else:
            part["sampling"] = settings


def get_default_seal_step(part: Mapping[str, Any]) -> int | None:
    """The step a part counts toward when the caller names none: its consuming step, else its
    scheduled step."""
    for name in ("consumed_step", "scheduled_step"):
        value = part.get(name)
        if isinstance(value, int) and not isinstance(value, bool):
            return value
    return None


def measure_bytes(value: Any) -> int:
    """The JSON size of ``value`` (what the batch caps count)."""
    return len(json.dumps(value, default=str))


def keep_last_turns(turns: list, limit: int) -> list:
    """The last of ``turns`` whose JSON fits ``limit`` bytes (the end is where the answer is); all of them when they
    fit, none when the last alone does not."""
    size = 2  # the list's brackets
    for index in range(len(turns) - 1, -1, -1):
        size += measure_bytes(turns[index]) + (2 if index < len(turns) - 1 else 0)  # ", " between items
        if size > limit:
            return turns[index + 1:]
    return turns


#: A run's pass mark from the job's environment (D22): the reward a rollout with no check of its own passes at, sent
#: as the plan's `default_reward_max`, which only fills a run with no mark yet. A `reward_max` in code wins.
PASS_MARK_ENV = "PROBE_PASS_MARK"


def read_env_pass_mark() -> tuple[float | None, bool]:
    """`PROBE_PASS_MARK` as (its finite number or None, whether it is set but is not one). Unset or blank: no mark,
    nothing wrong (the run states no mark)."""
    text = os.environ.get(PASS_MARK_ENV, "").strip()
    if not text:
        return None, False
    try:
        mark = float(text)
    except ValueError:
        return None, True
    return (mark, False) if math.isfinite(mark) else (None, True)


def cut_activity(activity: str | None, scrub: Callable[[str], str]) -> str | None:
    """The activity line, scrubbed, at most 512 characters (keeping its start: the tool and its command)."""
    if not activity:
        return None
    return scrub(" ".join(str(activity).split()))[:MAX_ACTIVITY_CHARS]


def split_unsupported(given: Any) -> tuple[dict[str, str], list[str]]:
    """`plan(unsupported=)` as (its valid entries: a `CaptureField` and a reason, one line, capped; the names of the
    rest)."""
    kept: dict[str, str] = {}
    left_out: list[str] = []
    for name, why in dict(given).items():
        reason = " ".join(str(why or "").split())[:MAX_REFUSAL_CHARS]
        if str(name) in {field.value for field in CaptureField} and reason:
            kept[str(name)] = reason
        else:
            left_out.append(str(name))
    return kept, left_out
