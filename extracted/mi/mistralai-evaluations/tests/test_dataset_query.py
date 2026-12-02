"""Run on part of an AI Studio dataset: ``Dataset(records=N | RecordRange(...) | [record IDs])``."""

import uuid
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from pydantic import ValidationError

from mistralai.evaluations._datasets import add_dataset_records, resolve_dataset
from mistralai.evaluations.api_models import DatasetQuery
from mistralai.evaluations.models import Dataset, RecordRange

DATASET_ID = "018f879d-20cd-7e9f-a1bc-2f4f08b6f170"
OTHER_DATASET_ID = "018f879d-20cd-7e9f-a1bc-2f4f08b6f171"


def _record(index: int) -> SimpleNamespace:
    return SimpleNamespace(id=f"record-{index}", payload={"index": index}, dataset_id=DATASET_ID)


def _paged_client(total: int, page_size: int = 100) -> tuple[MagicMock, AsyncMock]:
    """A client whose dataset has ``total`` records, listed ``page_size`` per page."""

    async def list_records(*, dataset_id: str, page_size: int, page: int) -> SimpleNamespace:
        start = (page - 1) * page_size
        end = min(total, start + page_size)
        return SimpleNamespace(
            records=SimpleNamespace(
                count=total,
                results=[_record(i) for i in range(start, end)],
                next="next" if end < total else None,
            )
        )

    client = MagicMock()
    mock = AsyncMock(side_effect=list_records)
    client.beta.observability.datasets.list_records_async = mock
    return client, mock


def _indices(resolved: Any) -> list[int]:
    return [record.input_record["index"] for record in resolved.records]


# --- Dataset validation ---


def test_dataset_defaults_to_the_whole_dataset() -> None:
    dataset = Dataset(slug="cma-gate")

    assert dataset.records is None


@pytest.mark.parametrize(
    ("records", "error"),
    [
        ([], "must not be an empty list"),
        (["not-a-uuid"], "'records' must be record UUIDs"),
        ([DATASET_ID, DATASET_ID], "must not contain duplicate record IDs"),
        ({"offset": -1}, "greater than or equal to 0"),
        ({"limit": 0}, "greater than or equal to 1"),
    ],
)
def test_dataset_rejects_invalid_selection(records: Any, error: str) -> None:
    with pytest.raises(ValidationError, match=error):
        Dataset(slug="cma-gate", records=records)


# --- Range ---


@pytest.mark.asyncio
async def test_limit_reads_only_the_first_page() -> None:
    client, list_records = _paged_client(total=1_200)

    resolved = await resolve_dataset(client, Dataset(id=DATASET_ID, records=5))

    assert _indices(resolved) == [0, 1, 2, 3, 4]
    list_records.assert_awaited_once_with(dataset_id=DATASET_ID, page_size=100, page=1)
    assert resolved.dataset_id == DATASET_ID
    assert resolved.query == DatasetQuery(offset=0, limit=5, dataset_record_count=1_200)


@pytest.mark.asyncio
async def test_range_across_pages_reads_only_the_pages_it_covers() -> None:
    client, list_records = _paged_client(total=1_200)

    resolved = await resolve_dataset(client, Dataset(id=DATASET_ID, records=RecordRange(offset=150, limit=100)))

    assert _indices(resolved) == list(range(150, 250))
    assert [call.kwargs["page"] for call in list_records.await_args_list] == [2, 3]
    assert resolved.records[0].dataset_record_id == "record-150"
    assert resolved.query == DatasetQuery(offset=150, limit=100, dataset_record_count=1_200)


@pytest.mark.asyncio
async def test_range_past_the_end_stops_at_the_last_record() -> None:
    client, _ = _paged_client(total=30)

    resolved = await resolve_dataset(client, Dataset(id=DATASET_ID, records=RecordRange(offset=20, limit=50)))

    assert _indices(resolved) == list(range(20, 30))


@pytest.mark.asyncio
async def test_offset_alone_selects_up_to_the_end() -> None:
    client, _ = _paged_client(total=250)

    resolved = await resolve_dataset(client, Dataset(id=DATASET_ID, records=RecordRange(offset=240)))

    assert _indices(resolved) == list(range(240, 250))
    assert resolved.query == DatasetQuery(offset=240, limit=None, dataset_record_count=250)


@pytest.mark.asyncio
async def test_offset_past_the_end_is_an_error() -> None:
    client, _ = _paged_client(total=30)

    with pytest.raises(ValueError, match="has 30 records: offset 200 selects none"):
        await resolve_dataset(client, Dataset(id=DATASET_ID, records=RecordRange(offset=200)))


@pytest.mark.asyncio
async def test_whole_dataset_records_no_query() -> None:
    client, _ = _paged_client(total=120)

    resolved = await resolve_dataset(client, Dataset(id=DATASET_ID))

    assert _indices(resolved) == list(range(120))
    assert resolved.query is None


@pytest.mark.asyncio
async def test_a_range_of_a_dataset_over_the_evaluation_limit_is_allowed() -> None:
    client, list_records = _paged_client(total=50_000)

    resolved = await resolve_dataset(client, Dataset(id=DATASET_ID, records=RecordRange(offset=20_000, limit=10)))

    assert _indices(resolved) == list(range(20_000, 20_010))
    list_records.assert_awaited_once_with(dataset_id=DATASET_ID, page_size=100, page=201)


@pytest.mark.asyncio
async def test_the_whole_of_a_dataset_over_the_evaluation_limit_is_still_rejected() -> None:
    client, _ = _paged_client(total=10_001)

    with pytest.raises(ValueError, match="exceeding the 10000-record evaluation limit"):
        await resolve_dataset(client, Dataset(id=DATASET_ID))


@pytest.mark.asyncio
async def test_a_range_over_the_evaluation_limit_is_rejected() -> None:
    client, _ = _paged_client(total=50_000)

    with pytest.raises(ValueError, match="the range selects 10001 records"):
        await resolve_dataset(client, Dataset(id=DATASET_ID, records=RecordRange(offset=100, limit=10_001)))


@pytest.mark.asyncio
async def test_a_dataset_that_changes_during_the_range_is_an_error() -> None:
    counts = iter([300, 301])

    async def list_records(*, dataset_id: str, page_size: int, page: int) -> SimpleNamespace:
        start = (page - 1) * page_size
        return SimpleNamespace(
            records=SimpleNamespace(
                count=next(counts),
                results=[_record(i) for i in range(start, start + page_size)],
                next="next",
            )
        )

    client = MagicMock()
    client.beta.observability.datasets.list_records_async = AsyncMock(side_effect=list_records)

    with pytest.raises(ValueError, match="record count changed from 300 to 301"):
        await resolve_dataset(client, Dataset(id=DATASET_ID, records=RecordRange(offset=50, limit=100)))


# --- Record IDs ---


class _NotFoundError(Exception):
    status_code = 404


def _records_client(records: dict[str, SimpleNamespace]) -> tuple[MagicMock, AsyncMock]:
    async def fetch(*, dataset_record_id: str) -> SimpleNamespace:
        if dataset_record_id not in records:
            raise _NotFoundError
        return records[dataset_record_id]

    client = MagicMock()
    mock = AsyncMock(side_effect=fetch)
    client.beta.observability.datasets.records.fetch_async = mock
    client.beta.observability.datasets.fetch_async = AsyncMock(return_value=SimpleNamespace(id=DATASET_ID))
    return client, mock


def _id_record(record_id: str, dataset_id: str = DATASET_ID) -> SimpleNamespace:
    return SimpleNamespace(id=record_id, payload={"id": record_id}, dataset_id=dataset_id)


@pytest.mark.asyncio
async def test_record_ids_are_fetched_in_the_given_order() -> None:
    ids = [str(uuid.uuid4()) for _ in range(3)]
    client, _ = _records_client({record_id: _id_record(record_id) for record_id in ids})
    wanted = [ids[2], ids[0]]

    resolved = await resolve_dataset(client, Dataset(slug="cma-gate", records=wanted))

    assert [record.input_record["id"] for record in resolved.records] == wanted
    assert [record.dataset_record_id for record in resolved.records] == wanted
    assert resolved.dataset_id == DATASET_ID
    assert resolved.query == DatasetQuery(record_ids=wanted)
    client.beta.observability.datasets.list_records_async.assert_not_called()


@pytest.mark.asyncio
async def test_record_ids_missing_or_from_another_dataset_are_an_error() -> None:
    known, foreign, missing = (str(uuid.uuid4()) for _ in range(3))
    client, _ = _records_client({known: _id_record(known), foreign: _id_record(foreign, dataset_id=OTHER_DATASET_ID)})

    with pytest.raises(ValueError, match="has no record with id") as error:
        await resolve_dataset(client, Dataset(id=DATASET_ID, records=[known, foreign, missing]))

    assert foreign in str(error.value)
    assert missing in str(error.value)
    assert known not in str(error.value)


@pytest.mark.asyncio
async def test_record_fetch_errors_other_than_not_found_propagate() -> None:
    record_id = str(uuid.uuid4())
    client = MagicMock()
    client.beta.observability.datasets.records.fetch_async = AsyncMock(side_effect=RuntimeError("boom"))

    with pytest.raises(RuntimeError, match="boom"):
        await resolve_dataset(client, Dataset(id=DATASET_ID, records=[record_id]))


# --- add_records ---


@pytest.mark.asyncio
async def test_add_records_rejects_a_selection() -> None:
    with pytest.raises(ValueError, match="Records are added to the whole dataset"):
        await add_dataset_records(MagicMock(), Dataset(id=DATASET_ID, records=5), [{"payload": {}}])


# --- optimize() candidates ---


def _resolved(query: DatasetQuery | None) -> Any:
    from mistralai.evaluations._datasets import ResolvedDataset
    from mistralai.evaluations.models import EvaluationRunRecord

    records = tuple(
        EvaluationRunRecord(input_record={"index": i}, dataset_record_id=str(uuid.UUID(int=i))) for i in range(3)
    )
    return ResolvedDataset(records=records, dataset_id=DATASET_ID, query=query)


def test_candidate_of_a_whole_dataset_search_records_no_query() -> None:
    from mistralai.evaluations.optimization.runtime import _candidate_dataset

    resolved = _resolved(None)

    candidate = _candidate_dataset(resolved, [resolved.records[0].input_record])

    assert candidate.query is None


def test_candidate_over_the_whole_selection_keeps_its_query() -> None:
    from mistralai.evaluations.optimization.runtime import _candidate_dataset

    query = DatasetQuery(offset=0, limit=3, dataset_record_count=50)
    resolved = _resolved(query)

    candidate = _candidate_dataset(resolved, [record.input_record for record in resolved.records])

    assert candidate.query == query


def test_candidate_sample_of_a_selection_is_recorded_by_record_id() -> None:
    from mistralai.evaluations.optimization.runtime import _candidate_dataset

    resolved = _resolved(DatasetQuery(offset=0, limit=3, dataset_record_count=50))

    candidate = _candidate_dataset(resolved, [resolved.records[2].input_record, resolved.records[0].input_record])

    assert candidate.query == DatasetQuery(record_ids=[str(uuid.UUID(int=2)), str(uuid.UUID(int=0))])


def test_candidate_with_a_rebuilt_record_records_no_query() -> None:
    from mistralai.evaluations.optimization.runtime import _candidate_dataset

    resolved = _resolved(DatasetQuery(offset=0, limit=3, dataset_record_count=50))

    candidate = _candidate_dataset(resolved, [{"index": 0}])

    assert candidate.query is None


@pytest.mark.parametrize(
    ("record_dataset_id", "dataset_id"),
    [
        ("0b8f5c2e-1d3a-4c5b-9e7f-112233445566", "0B8F5C2E-1D3A-4C5B-9E7F-112233445566"),
        ("0b8f5c2e-1d3a-4c5b-9e7f-112233445566", "0b8f5c2e1d3a4c5b9e7f112233445566"),
        (uuid.UUID("0b8f5c2e-1d3a-4c5b-9e7f-112233445566"), "0b8f5c2e-1d3a-4c5b-9e7f-112233445566"),
    ],
)
def test_same_id_ignores_uuid_formatting(record_dataset_id: object, dataset_id: str) -> None:
    from mistralai.evaluations._datasets import _same_id

    assert _same_id(record_dataset_id, dataset_id)
    assert not _same_id(record_dataset_id, "11111111-1d3a-4c5b-9e7f-112233445566")


def test_record_ids_duplicates_compare_as_uuids() -> None:
    record_id = "0b8f5c2e-1d3a-4c5b-9e7f-112233445566"
    with pytest.raises(ValueError, match="must not contain duplicate record IDs"):
        Dataset(slug="cma-gate", records=[record_id, record_id.upper()])
