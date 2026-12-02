from __future__ import annotations

import asyncio
import json
import time
import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, cast
from urllib.parse import quote, urlencode

import structlog

from mistralai.evaluations._api import _ObservabilityAPI
from mistralai.evaluations.api_models import DatasetQuery, DatasetQuerySplit
from mistralai.evaluations.models import (
    MAX_EVALUATION_INPUT_RECORDS,
    Dataset,
    DatasetSplit,
    EvaluationRunRecord,
    RecordRange,
)
from mistralai.evaluations.utils import (
    DATASET_RECORDS_BATCH_BYTES,
    DatasetRecordInput,
    dataset_record_requests,
    dataset_records_batches,
)

if TYPE_CHECKING:
    from mistralai.client import Mistral

    from mistralai.evaluations._endpoints import _ObservabilityEndpoints


logger = structlog.get_logger(__name__)

MANAGED_DATASET_PAGE_SIZE = 100
# Records fetched at once for ``Dataset(records=[...])``.
RECORD_FETCH_CONCURRENCY = 10


@dataclass(frozen=True)
class ResolvedDataset:
    records: tuple[EvaluationRunRecord, ...]
    dataset_id: str | None
    # The part of the dataset the records are (recorded on the run as `dataset_query`). None: the whole dataset.
    query: DatasetQuery | None = None

    @property
    def payloads(self) -> list[Mapping[str, Any]]:
        return [record.input_record for record in self.records]


def _validated_managed_dataset_count(dataset_id: str, reported_count: int, expected_count: int | None) -> int:
    if reported_count > MAX_EVALUATION_INPUT_RECORDS:
        msg = (
            f"Dataset {dataset_id!r} contains {reported_count} records, exceeding the "
            f"{MAX_EVALUATION_INPUT_RECORDS}-record evaluation limit"
        )
        raise ValueError(msg)
    if expected_count is not None and reported_count != expected_count:
        msg = (
            f"Dataset {dataset_id!r} changed while it was being resolved: "
            f"record count changed from {expected_count} to {reported_count}"
        )
        raise ValueError(msg)
    return reported_count


async def _resolve_managed_dataset_id(client: Mistral, dataset: Dataset) -> str:
    if dataset.id is not None:
        return dataset.id

    # Dataset validation guarantees a slug whenever the ID is absent.
    dataset_slug = cast(str, dataset.slug)
    resolved_dataset = await client.beta.observability.datasets.fetch_async(dataset_id=dataset_slug)
    return resolved_dataset.id


async def resolve_dataset(
    client: Mistral,
    dataset: Dataset | ResolvedDataset | Sequence[Mapping[str, Any]],
) -> ResolvedDataset:
    if isinstance(dataset, ResolvedDataset):
        return dataset
    if not isinstance(dataset, Dataset):
        return ResolvedDataset(
            records=tuple(EvaluationRunRecord(input_record=record) for record in dataset),
            dataset_id=None,
        )

    dataset_id = await _resolve_managed_dataset_id(client, dataset)
    started_at = time.perf_counter()
    logger.info(
        "Resolving managed dataset",
        dataset_id=dataset_id,
        page_size=MANAGED_DATASET_PAGE_SIZE,
    )
    if isinstance(dataset.records, list):
        resolved = await _resolve_record_ids(client, dataset_id, dataset.records)
        pages = 0
    else:
        record_range = _record_range(dataset.records)
        resolved, pages = await _resolve_range(
            client,
            dataset_id,
            offset=record_range.offset,
            limit=record_range.limit,
            split=dataset.split_selection,
            dataset_name=dataset_identifier(dataset),
        )
    logger.info(
        "Managed dataset resolved",
        dataset_id=dataset_id,
        records=len(resolved.records),
        **({"pages": pages} if pages else {}),
        duration_ms=round((time.perf_counter() - started_at) * 1000),
    )
    return resolved


def _record_range(records: int | RecordRange | None) -> RecordRange:
    """The range a count or no selection stands for: the first N records, or the whole dataset."""
    if records is None:
        return RecordRange()
    if isinstance(records, int):
        return RecordRange(limit=records)
    return records


def _check_unchanged(dataset_id: str, count: int, expected_count: int | None) -> int:
    if expected_count is not None and count != expected_count:
        msg = (
            f"Dataset {dataset_id!r} changed while it was being resolved: "
            f"record count changed from {expected_count} to {count}"
        )
        raise ValueError(msg)
    return count


@dataclass(frozen=True)
class _RecordsPage:
    count: int
    has_next: bool
    # (record ID, payload), in the order the API lists them.
    records: list[tuple[str, Mapping[str, Any]]]


async def _fetch_records_page(client: Mistral, dataset_id: str, page: int, split: DatasetSplit | None) -> _RecordsPage:
    if split is None:
        response = await client.beta.observability.datasets.list_records_async(
            dataset_id=dataset_id,
            page_size=MANAGED_DATASET_PAGE_SIZE,
            page=page,
        )
        result = response.records
        return _RecordsPage(
            count=result.count,
            has_next=bool(result.next),
            records=[(str(record.id), record.payload) for record in result.results or []],
        )
    # Released `mistralai` clients do not have the split filter yet: call the endpoint directly.
    query = urlencode(
        {"page": page, "page_size": MANAGED_DATASET_PAGE_SIZE, "split": split.key, "split_path": split.path}
    )
    body = await _ObservabilityAPI.from_client(client).get(f"/datasets/{quote(dataset_id, safe='')}/records?{query}")
    page_result: dict[str, Any] = body["records"]
    results: list[dict[str, Any]] = page_result.get("results") or []
    for record in results:
        _check_in_split(dataset_id, record, split)
    return _RecordsPage(
        count=page_result["count"],
        has_next=bool(page_result.get("next")),
        records=[(str(record["id"]), record["payload"]) for record in results],
    )


def _label_text(value: object) -> str | None:
    """A label as the server compares it (Postgres `#>>`): strings as is, other scalars as JSON."""
    if value is None or isinstance(value, str):
        return value
    return json.dumps(value)


def _check_in_split(dataset_id: str, record: Mapping[str, Any], split: DatasetSplit) -> None:
    """Fail on a record outside the split.

    A server that predates split filtering ignores the `split` query parameter and lists the whole dataset: the run
    would then evaluate every record without a word.
    """
    column, *keys = split.path.split(".")
    label: object = record.get(column)
    for key in keys:
        label = label.get(key) if isinstance(label, Mapping) else None
    if isinstance(label, Mapping | list | float):
        # Postgres renders nested JSON and floats its own way (`0.000001`, not `1e-06`): not comparable here, the
        # server already filtered them.
        return
    if _label_text(label) != split.key:
        msg = (
            f"Dataset {dataset_id!r}: the API returned a record outside the split {split.key!r} "
            f"({split.path} = {label!r}). The API server does not support dataset splits yet; update it, or run "
            "without 'split'."
        )
        raise ValueError(msg)


async def _resolve_range(
    client: Mistral,
    dataset_id: str,
    *,
    offset: int,
    limit: int | None,
    split: DatasetSplit | None = None,
    dataset_name: str | None = None,
) -> tuple[ResolvedDataset, int]:
    """Fetch the records ``[offset, offset + limit)`` of the dataset (or of its split), in the order the API
    lists them.

    Only the pages that cover the range are read. ``offset == 0`` and ``limit is None`` is the whole dataset (or
    the whole split). Also returns the number of pages read.
    """
    whole = offset == 0 and limit is None and split is None
    records: list[EvaluationRunRecord] = []
    seen_record_ids: set[str] = set()
    count: int | None = None
    end: int | None = None
    first_page = offset // MANAGED_DATASET_PAGE_SIZE + 1
    page = first_page
    position = (page - 1) * MANAGED_DATASET_PAGE_SIZE

    while True:
        result = await _fetch_records_page(client, dataset_id, page, split)
        if whole:
            count = _validated_managed_dataset_count(dataset_id, result.count, count)
        else:
            count = _check_unchanged(dataset_id, result.count, count)
        if end is None:
            if split is not None and count == 0:
                msg = f"dataset {dataset_name or dataset_id!r} has no record with {split.path} = {split.key!r}"
                raise ValueError(msg)
            end = _range_end(dataset_id, count, offset=offset, limit=limit, split=split)

        page_records = result.records
        for record_id, payload in page_records:
            if offset <= position < end:
                if record_id in seen_record_ids:
                    msg = f"Dataset {dataset_id!r} changed while it was being resolved: duplicate record {record_id!r}"
                    raise ValueError(msg)
                seen_record_ids.add(record_id)
                records.append(EvaluationRunRecord(input_record=dict(payload), dataset_record_id=record_id))
            position += 1

        logger.debug(
            "Fetched managed dataset page",
            dataset_id=dataset_id,
            page=page,
            records=len(page_records),
            fetched=len(records),
            total=count,
        )

        if not result.has_next or position >= end:
            break
        page += 1

    expected = end - offset
    if len(records) != expected:
        msg = (
            f"Dataset {dataset_id!r} changed while it was being resolved: "
            f"expected {expected} records but fetched {len(records)}"
        )
        raise ValueError(msg)

    query = None if whole else _range_query(count, offset=offset, limit=limit, split=split)
    return ResolvedDataset(records=tuple(records), dataset_id=dataset_id, query=query), page - first_page + 1


def _range_query(count: int, *, offset: int, limit: int | None, split: DatasetSplit | None) -> DatasetQuery:
    """What the run records. With a split, ``count`` is the split's; the server sets the dataset's size."""
    if split is None:
        return DatasetQuery(offset=offset, limit=limit, dataset_record_count=count)
    is_range = offset != 0 or limit is not None
    return DatasetQuery(
        offset=offset if is_range else None,
        limit=limit,
        split=DatasetQuerySplit(key=split.key, path=split.path, record_count=count),
    )


def _range_end(
    dataset_id: str, count: int, *, offset: int, limit: int | None, split: DatasetSplit | None = None
) -> int:
    """The end (exclusive) of the range: past the last record, it stops at the last record.

    ``count`` is the size of the split when there is one, and the range counts within it.
    """
    if offset == 0 and limit is None and split is None:
        return count
    records = "records" if split is None else f"records in the split {split.key!r}"
    if offset >= count:
        msg = f"Dataset {dataset_id!r} has {count} {records}: offset {offset} selects none"
        raise ValueError(msg)
    end = count if limit is None else min(count, offset + limit)
    if end - offset > MAX_EVALUATION_INPUT_RECORDS:
        selection = "the range" if split is None or offset or limit is not None else f"the split {split.key!r}"
        msg = (
            f"Dataset {dataset_id!r}: {selection} selects {end - offset} records, exceeding the "
            f"{MAX_EVALUATION_INPUT_RECORDS}-record evaluation limit; pass at most "
            f"{MAX_EVALUATION_INPUT_RECORDS} records (RecordRange(offset=..., limit=...))"
        )
        raise ValueError(msg)
    return end


def _same_id(left: object, right: object) -> bool:
    """Compare two ids as UUIDs, so case, hyphenation and str-vs-UUID do not matter."""
    try:
        return uuid.UUID(str(left)) == uuid.UUID(str(right))
    except ValueError:
        return str(left) == str(right)


async def _resolve_record_ids(client: Mistral, dataset_id: str, record_ids: Sequence[str]) -> ResolvedDataset:
    """Fetch the given records, in the given order. Fails if one is not a record of the dataset."""
    semaphore = asyncio.Semaphore(RECORD_FETCH_CONCURRENCY)

    async def fetch(record_id: str) -> EvaluationRunRecord | None:
        async with semaphore:
            try:
                record = await client.beta.observability.datasets.records.fetch_async(dataset_record_id=record_id)
            except Exception as exc:
                if getattr(exc, "status_code", None) == 404:
                    return None
                raise
        if not _same_id(record.dataset_id, dataset_id):
            return None
        return EvaluationRunRecord(input_record=dict(record.payload), dataset_record_id=str(record.id))

    fetched = await asyncio.gather(*(fetch(record_id) for record_id in record_ids))
    missing = [record_id for record_id, record in zip(record_ids, fetched, strict=True) if record is None]
    if missing:
        shown = ", ".join(repr(record_id) for record_id in missing[:5])
        more = f" (and {len(missing) - 5} more)" if len(missing) > 5 else ""
        msg = f"Dataset {dataset_id!r} has no record with id {shown}{more}"
        raise ValueError(msg)
    records = tuple(record for record in fetched if record is not None)
    return ResolvedDataset(
        records=records,
        dataset_id=dataset_id,
        query=DatasetQuery(record_ids=list(record_ids)),
    )


def dataset_identifier(dataset: Dataset) -> str:
    # Dataset validation guarantees exactly one of the two.
    return cast(str, dataset.id if dataset.id is not None else dataset.slug)


async def add_dataset_records(
    endpoints: _ObservabilityEndpoints,
    dataset: Dataset,
    records: Sequence[DatasetRecordInput],
    record_ids: Sequence[str] | None = None,
) -> list[str]:
    """Add records to a managed dataset in batches. Returns the record IDs, in order."""
    if dataset.records is not None or dataset.split is not None:
        msg = "Records are added to the whole dataset: drop 'records' and 'split' from the Dataset"
        raise ValueError(msg)
    if record_ids is None:
        record_ids = [str(uuid.uuid4()) for _ in records]
    requests = dataset_record_requests(records, record_ids)
    identifier = dataset_identifier(dataset)
    created: list[str] = []
    for batch in dataset_records_batches(requests, DATASET_RECORDS_BATCH_BYTES):
        created.extend(await endpoints.create_dataset_records(identifier, batch))
    logger.info("Dataset records added", dataset=identifier, count=len(created))
    return created
