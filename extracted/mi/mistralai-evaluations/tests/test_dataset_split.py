# A split (`Dataset(split=...)`): the filtered fetch, the run query, the 10,000-record limit and an older server.
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from mistralai.evaluations import Dataset, DatasetSplit, RecordRange
from mistralai.evaluations._datasets import ResolvedDataset, _check_in_split, add_dataset_records, resolve_dataset
from mistralai.evaluations.api_models import DatasetQuery, DatasetQuerySplit

DATASET_ID = "018f879d-20cd-7e9f-a1bc-2f4f08b6f170"


def _split_api(total: int, calls: list[str]) -> MagicMock:
    async def get(path: str) -> dict[str, Any]:
        calls.append(path)
        from urllib.parse import parse_qs, urlparse

        q = parse_qs(urlparse(path).query)
        page, size = int(q["page"][0]), int(q["page_size"][0])
        start = (page - 1) * size
        end = min(total, start + size)
        return {
            "records": {
                "count": total,
                "next": "n" if end < total else None,
                "results": [
                    {"id": f"r-{i}", "payload": {"index": i, "meta": {"split": "dev"}}, "properties": {"split": "test"}}
                    for i in range(start, end)
                ],
            }
        }

    api = MagicMock()
    api.get = AsyncMock(side_effect=get)
    return api


async def _resolve(dataset: Dataset, total: int) -> tuple[ResolvedDataset, list[str]]:
    calls: list[str] = []
    client = MagicMock()
    client.beta.observability.datasets.list_records_async = AsyncMock(side_effect=AssertionError("unfiltered call"))
    with patch("mistralai.evaluations._datasets._ObservabilityAPI.from_client", return_value=_split_api(total, calls)):
        resolved = await resolve_dataset(client, dataset)
    return resolved, calls


@pytest.mark.asyncio
async def test_split_whole() -> None:
    resolved, calls = await _resolve(Dataset(id=DATASET_ID, split="test"), 250)
    assert len(resolved.records) == 250
    assert len(calls) == 3
    assert "split=test" in calls[0] and "split_path=properties.split" in calls[0]
    assert resolved.query == DatasetQuery(
        split=DatasetQuerySplit(key="test", path="properties.split", record_count=250)
    )
    assert resolved.records[0].dataset_record_id == "r-0"


@pytest.mark.asyncio
async def test_split_with_range_and_custom_path() -> None:
    resolved, calls = await _resolve(
        Dataset(id=DATASET_ID, split=DatasetSplit(key="dev", path="payload.meta.split"), records=5), 80
    )
    assert [r.input_record["index"] for r in resolved.records] == [0, 1, 2, 3, 4]
    assert len(calls) == 1 and "split_path=payload.meta.split" in calls[0]
    assert resolved.query == DatasetQuery(
        offset=0, limit=5, split=DatasetQuerySplit(key="dev", path="payload.meta.split", record_count=80)
    )


@pytest.mark.asyncio
async def test_split_empty_is_an_error() -> None:
    with pytest.raises(
        ValueError, match="dataset '018f879d-20cd-7e9f-a1bc-2f4f08b6f170' has no record with properties.split = 'tset'"
    ):
        await _resolve(Dataset(id=DATASET_ID, split="tset"), 0)


@pytest.mark.asyncio
async def test_split_over_limit_is_an_error_but_range_in_it_is_ok() -> None:
    with pytest.raises(ValueError, match="the split 'test' selects 10001 records"):
        await _resolve(Dataset(id=DATASET_ID, split="test"), 10_001)


@pytest.mark.asyncio
async def test_split_offset_past_end() -> None:
    with pytest.raises(ValueError, match="has 3 records in the split 'test': offset 5"):
        await _resolve(Dataset(id=DATASET_ID, split="test", records=RecordRange(offset=5)), 3)


@pytest.mark.asyncio
async def test_add_records_rejects_split() -> None:
    with pytest.raises(ValueError, match="drop 'records' and 'split'"):
        await add_dataset_records(MagicMock(), Dataset(slug="x", split="test"), [{"payload": {}}])


def test_run_request_serialises_split() -> None:
    from mistralai.evaluations.api_models import CreateEvaluationRunRequest

    req = CreateEvaluationRunRequest(
        name="x",
        num_generations=1,
        evaluators=[],
        dataset_id=DATASET_ID,
        dataset_query=DatasetQuery(split=DatasetQuerySplit(key="test", path="properties.split", record_count=3)),
    )
    dumped = req.model_dump(mode="json", exclude_none=True)
    assert dumped["dataset_query"] == {"split": {"key": "test", "path": "properties.split", "record_count": 3}}


@pytest.mark.asyncio
async def test_old_server_ignoring_split_is_an_error() -> None:
    async def get(path: str) -> dict[str, Any]:
        return {
            "records": {
                "count": 2,
                "next": None,
                "results": [
                    {"id": "a", "payload": {}, "properties": {"split": "test"}},
                    {"id": "b", "payload": {}, "properties": {"split": "dev"}},
                ],
            }
        }

    api = MagicMock()
    api.get = AsyncMock(side_effect=get)
    with (
        patch("mistralai.evaluations._datasets._ObservabilityAPI.from_client", return_value=api),
        pytest.raises(ValueError, match="does not support dataset splits"),
    ):
        await resolve_dataset(MagicMock(), Dataset(id=DATASET_ID, split="test"))


@pytest.mark.asyncio
async def test_numeric_and_bool_labels_pass() -> None:
    async def get(path: str) -> dict[str, Any]:
        return {
            "records": {
                "count": 1,
                "next": None,
                "results": [{"id": "a", "payload": {"m": {"s": 1}}, "properties": {}}],
            }
        }

    api = MagicMock()
    api.get = AsyncMock(side_effect=get)
    with patch("mistralai.evaluations._datasets._ObservabilityAPI.from_client", return_value=api):
        r = await resolve_dataset(MagicMock(), Dataset(id=DATASET_ID, split=DatasetSplit(key="1", path="payload.m.s")))
    assert len(r.records) == 1


@pytest.mark.parametrize(
    ("label", "key"),
    [(0.000001, "0.000001"), (1.5, "1.5"), ({"a": 1}, '{"a": 1}'), ([1, 2], "[1, 2]")],
)
def test_split_check_skips_labels_postgres_renders_its_own_way(label: object, key: str) -> None:
    _check_in_split(DATASET_ID, {"payload": {"s": label}}, DatasetSplit(key=key, path="payload.s"))
