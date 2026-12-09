from __future__ import annotations

import json
from typing import Any
from urllib.parse import quote, urlencode
from uuid import UUID

from pydantic import ConfigDict, JsonValue

from .client import EvalClient
from .models import (
    Dataset,
    DatasetColumn,
    DatasetRow,
    EvalProgram,
    EvalSuite,
    Evaluator,
    Model,
    ReferenceOutput,
    ReplayMessage,
    ReplayRow,
    dataset_uuid,
    validate_threshold,
)


class _DatasetPage(Dataset):
    next_cursor: str | None


class _SavedEvent(Model):
    model_config = ConfigDict(extra="ignore")
    messages: list[ReplayMessage]


class _EventPart(_SavedEvent):
    index: int


class _EventsPage(Model):
    model_config = ConfigDict(extra="ignore")
    events: list[_EventPart]
    next_cursor: str | None = None


async def read_dataset(
    client: EvalClient,
    dataset_id: str | UUID,
    *,
    version_id: str | UUID | None = None,
    query_url: str | None = None,
) -> Dataset:
    """Read all rows and trace cells from one dataset version."""
    dataset_id = dataset_uuid(dataset_id)
    version = UUID(str(version_id)) if version_id is not None else None
    path = f"/v1/datasets/{dataset_id}"
    version_path = f"{path}/versions/{version}" if version is not None else path

    async def read_page(route: str, **query: str | int) -> Any:
        return await client.request("GET", f"{route}?{urlencode(query)}", query_url=query_url)

    page = _DatasetPage.model_validate(await read_page(version_path, limit=100))
    identity = page.dataset
    if identity.id != dataset_id:
        raise ValueError("Dataset response returned a different dataset")
    if version is not None and identity.version_id != version:
        raise ValueError("Dataset response returned a different version")
    rows = list(page.rows)
    while page.next_cursor is not None:
        page = _DatasetPage.model_validate(
            await read_page(version_path, limit=100, cursor=page.next_cursor)
        )
        if page.dataset.id != identity.id or page.dataset.version_id != identity.version_id:
            raise ValueError("Dataset pagination returned a different dataset version")
        rows.extend(page.rows)

    dataset = Dataset(dataset=identity, rows=rows)
    trace_columns = [
        column.name for column in identity.columns
        if is_trace_column(column)
    ]
    for row in dataset.rows:
        for name in trace_columns:
            cell = row.values.get(name)
            cursor = cell.get("events_cursor") if isinstance(cell, dict) else None
            if not isinstance(cursor, str):
                continue
            events: dict[int, list[ReplayMessage]] = {}
            while cursor is not None:
                parts = _EventsPage.model_validate(await read_page(f"{path}/events", cursor=cursor))
                for event in parts.events:
                    events.setdefault(event.index, []).extend(event.messages)
                cursor = parts.next_cursor
            row.values[name] = {
                "events": [
                    _SavedEvent(messages=events[index]).wire()
                    for index in sorted(events)
                ]
            }
    return dataset


def is_trace_column(column: DatasetColumn) -> bool:
    return column.role == "history" or (
        column.role in ("input", "output") and column.type == "trace"
    )


def _trace_events(cell: JsonValue) -> list[_SavedEvent]:
    if not isinstance(cell, dict):
        return []
    if isinstance(cell.get("events"), list):
        return [_SavedEvent.model_validate(event) for event in cell["events"]]
    if isinstance(cell.get("messages"), list):
        return [_SavedEvent.model_validate(cell)]
    return []


def _message_text(message: ReplayMessage) -> str | None:
    if not isinstance(message.content, list):
        return message.content
    parts = [part.text for part in message.content if part.type == "text"]
    return "\n".join(parts) if parts else None


def _cell_text(value: JsonValue) -> str:
    return value if isinstance(value, str) else json.dumps(
        value, ensure_ascii=False, separators=(",", ":")
    )


def _preferred_output(label: DatasetColumn, value: JsonValue) -> str | None:
    if isinstance(value, str):
        return value if value != "tie" and value in label.of else None
    if not isinstance(value, list) or not value:
        return None
    first = value[0]
    if isinstance(first, list) and len(first) == 1:
        winner = first[0]
        if isinstance(winner, str) and winner in label.of:
            return winner
    return None


def reference_column(columns: list[DatasetColumn], row: DatasetRow) -> DatasetColumn | None:
    outputs = [column for column in columns if column.role == "output"]
    marked = next((column for column in outputs if column.is_reference), None)
    if marked is not None:
        return marked
    for label in columns:
        if label.role == "label" and label.type == "preference":
            preferred = _preferred_output(label, row.values.get(label.name))
            match = next((column for column in outputs if column.name == preferred), None)
            if match is not None:
                return match
    return outputs[0] if outputs else None


def replay_row(columns: list[DatasetColumn], row: DatasetRow) -> ReplayRow:
    input_column = next((column for column in columns if column.role == "input"), None)
    history_column = next((column for column in columns if column.role == "history"), None)
    prompt = row.values.get(input_column.name) if input_column is not None else None
    history = []
    if input_column is not None and is_trace_column(input_column):
        events = _trace_events(prompt)
        messages = events[-1].messages if events else []
        user = next((message for message in reversed(messages) if message.role == "user"), None)
        prompt = _message_text(user) if user is not None else None
        history = events[:-1]
    if history_column is not None:
        history = _trace_events(row.values.get(history_column.name))
    reference = reference_column(columns, row)

    def cells(role: str) -> dict[str, JsonValue]:
        return {
            column.name: value
            for column in columns
            if column.role == role and (value := row.values.get(column.name)) is not None
        }

    return ReplayRow(
        id=row.id,
        input=prompt,
        history=[message for event in history for message in event.messages],
        outputs=cells("output"),
        reference_output=reference_output(reference, row.values.get(reference.name))
        if reference is not None else None,
        labels=cells("label"),
        metadata={name: _cell_text(value) for name, value in cells("metadata").items()},
    )


def reference_output(column: DatasetColumn, cell: JsonValue) -> ReferenceOutput | None:
    if cell is None:
        return None

    kind = "trace" if is_trace_column(column) else "json"
    value = cell
    if kind == "trace":
        events = _trace_events(cell)
        messages = events[-1].messages if events else []
        value = next(
            (
                text
                for message in reversed(messages)
                if message.role == "assistant" and (text := _message_text(message)) is not None
            ),
            None,
        )
    return ReferenceOutput(
        source={"column": column.name},
        kind=kind,
        value=value,
    )


async def read_evaluator(
    client: EvalClient, slug: str, *, query_url: str | None = None
) -> EvalProgram:
    data = (
        await client.request(
            "GET", f"/v1/evals/{quote(slug, safe='')}", query_url=query_url
        )
    )["data"]
    if data["slug"] != slug:
        raise ValueError("Evaluator response returned a different slug")
    return EvalProgram(
        slug=data["slug"],
        name=data["name"],
        output=data["outputType"],
        execution_mode=data["kind"],
        source=data["programSource"],
        description=data.get("description"),
        intent=data["intent"],
        rules=data["rules"],
        expected={"evalId": data["id"], "programVersion": data["programVersion"]},
    )


async def resolve_suite_evaluators(
    client: EvalClient,
    definition: EvalSuite,
    *,
    query_url: str | None = None,
) -> EvalSuite:
    for entry in definition.evaluators:
        if (
            isinstance(entry.evaluator, EvalProgram)
            and entry.evaluator.expected is None
        ):
            raise ValueError(
                "Create hosted evaluator source in Raindrop and reference its slug"
            )
    entries = []
    for entry in definition.evaluators:
        evaluator = (
            await read_evaluator(client, entry.evaluator, query_url=query_url)
            if isinstance(entry.evaluator, str)
            else entry.evaluator
        )
        validate_threshold(evaluator.output, entry.threshold)
        entries.append(
            Evaluator(
                evaluator=evaluator, threshold=entry.threshold, criteria=entry.criteria
            )
        )
    return definition.model_copy(update={"evaluators": entries})


async def publish_eval_suite(
    client: EvalClient,
    definition: EvalSuite,
    *,
    query_url: str | None = None,
) -> EvalSuite:
    suite = await resolve_suite_evaluators(client, definition, query_url=query_url)
    dataset = await read_dataset(
        client, definition.dataset, version_id=definition.dataset_version_id, query_url=query_url
    )
    if dataset.dataset.version_id is None:
        raise ValueError("Dataset has no version yet")
    return suite.model_copy(update={"dataset_version_id": dataset.dataset.version_id})


async def list_evaluators(client: EvalClient, *, query_url: str | None = None) -> Any:
    return await client.request("GET", "/v1/evals", query_url=query_url)
