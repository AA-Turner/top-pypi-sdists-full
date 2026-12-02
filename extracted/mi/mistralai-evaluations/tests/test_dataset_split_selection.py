# Every combination of a split with a record selection (`records=`), end to end in the SDK.
from collections.abc import Sequence
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch
from urllib.parse import parse_qs, urlparse

import pytest
from pydantic import ValidationError

from mistralai.evaluations import Dataset, DatasetSplit, RecordRange
from mistralai.evaluations._datasets import add_dataset_records, resolve_dataset
from mistralai.evaluations.api_models import DatasetQuery, DatasetQuerySplit

DATASET_ID = "018f879d-20cd-7e9f-a1bc-2f4f08b6f170"
TOTAL = 400


def _rid(i: int) -> str:
    return f"00000000-0000-4000-8000-{i:012d}"


def _record(i: int) -> dict[str, Any]:
    # properties.split: every 5th record is "test" (80 of 400); payload.bucket: i % 5, a number.
    return {
        "id": _rid(i),
        "dataset_id": DATASET_ID,
        "payload": {"index": i, "bucket": i % 5},
        "properties": {"split": "test" if i % 5 == 0 else "dev"},
    }


ALL = [_record(i) for i in range(TOTAL)]


def _label(record: dict[str, Any], path: str) -> object:
    value: object = record
    for key in path.split("."):
        value = value.get(key) if isinstance(value, dict) else None
    return value


def _as_text(value: object) -> str | None:
    if value is None or isinstance(value, str):
        return value
    return str(value).lower() if isinstance(value, bool) else str(value)


def _in_split(split: DatasetSplit) -> list[dict[str, Any]]:
    return [r for r in ALL if _as_text(_label(r, split.path)) == split.key]


def _page(records: Sequence[dict[str, Any]], page: int, size: int) -> tuple[list[dict[str, Any]], bool]:
    start = (page - 1) * size
    return list(records[start : start + size]), start + size < len(records)


def _client() -> MagicMock:
    client = MagicMock()

    async def list_records_async(*, dataset_id: str, page_size: int, page: int = 1) -> Any:
        results, has_next = _page(ALL, page, page_size)
        return SimpleNamespace(
            records=SimpleNamespace(
                count=TOTAL,
                next="n" if has_next else None,
                results=[SimpleNamespace(id=r["id"], payload=r["payload"]) for r in results],
            )
        )

    async def fetch_record_async(*, dataset_record_id: str) -> Any:
        r = ALL[int(dataset_record_id.rsplit("-", 1)[1])]
        return SimpleNamespace(id=r["id"], dataset_id=DATASET_ID, payload=r["payload"])

    client.beta.observability.datasets.list_records_async = AsyncMock(side_effect=list_records_async)
    client.beta.observability.datasets.records.fetch_async = AsyncMock(side_effect=fetch_record_async)
    return client


def _split_api() -> MagicMock:
    async def get(path: str) -> dict[str, Any]:
        q = parse_qs(urlparse(path).query)
        split = DatasetSplit(key=q["split"][0], path=q["split_path"][0])
        selected = _in_split(split)
        results, has_next = _page(selected, int(q["page"][0]), int(q["page_size"][0]))
        return {"records": {"count": len(selected), "next": "n" if has_next else None, "results": results}}

    api = MagicMock()
    api.get = AsyncMock(side_effect=get)
    return api


async def _resolve(dataset: Dataset) -> Any:
    with patch("mistralai.evaluations._datasets._ObservabilityAPI.from_client", return_value=_split_api()):
        return await resolve_dataset(_client(), dataset)


SPLITS: dict[str, str | DatasetSplit | None] = {
    "no split": None,
    "split='test'": "test",
    "DatasetSplit(properties)": DatasetSplit(key="test", path="properties.split"),
    "DatasetSplit(payload, number)": DatasetSplit(key="1", path="payload.bucket"),
}
RECORDS: dict[str, int | RecordRange | list[str] | None] = {
    "whole": None,
    "records=5": 5,
    "RecordRange(offset=10)": RecordRange(offset=10),
    "RecordRange(limit=5)": RecordRange(limit=5),
    "RecordRange(offset=10, limit=5)": RecordRange(offset=10, limit=5),
    "RecordRange(offset=75, limit=10)": RecordRange(offset=75, limit=10),  # runs past the end of a split
    "ids": [_rid(3), _rid(0), _rid(7)],
}


def _expected_split(split: str | DatasetSplit | None) -> DatasetSplit | None:
    return DatasetSplit(key=split) if isinstance(split, str) else split


def _expected(split: DatasetSplit | None, records: int | RecordRange | None) -> tuple[list[str], DatasetQuery | None]:
    pool = ALL if split is None else _in_split(split)
    rng = RecordRange() if records is None else RecordRange(limit=records) if isinstance(records, int) else records
    end = len(pool) if rng.limit is None else min(len(pool), rng.offset + rng.limit)
    ids = [r["id"] for r in pool[rng.offset : end]]
    is_range = records is not None
    if split is None:
        query = DatasetQuery(offset=rng.offset, limit=rng.limit, dataset_record_count=TOTAL) if is_range else None
        return ids, query
    in_range = rng.offset != 0 or rng.limit is not None
    query = DatasetQuery(
        offset=rng.offset if in_range else None,
        limit=rng.limit,
        split=DatasetQuerySplit(key=split.key, path=split.path, record_count=len(pool)),
    )
    return ids, query


@pytest.mark.asyncio
@pytest.mark.parametrize("records_name", list(RECORDS))
@pytest.mark.parametrize("split_name", list(SPLITS))
async def test_split_x_records(split_name: str, records_name: str) -> None:
    split, records = SPLITS[split_name], RECORDS[records_name]

    if isinstance(records, list) and split is not None:
        with pytest.raises(ValidationError, match="Pick records by IDs or by split, not both"):
            Dataset(id=DATASET_ID, split=split, records=records)
        return

    dataset = Dataset(id=DATASET_ID, split=split, records=records)
    resolved = await _resolve(dataset)
    got = [r.dataset_record_id for r in resolved.records]

    if isinstance(records, list):
        assert got == records
        assert resolved.query == DatasetQuery(record_ids=records)
        return

    expected_ids, expected_query = _expected(_expected_split(split), records)
    assert got == expected_ids
    assert resolved.query == expected_query


@pytest.mark.asyncio
@pytest.mark.parametrize("records_name", list(RECORDS))
@pytest.mark.parametrize("split_name", list(SPLITS))
async def test_add_records_x_selection(split_name: str, records_name: str) -> None:
    split, records = SPLITS[split_name], RECORDS[records_name]
    if isinstance(records, list) and split is not None:
        return  # not a valid Dataset (covered above)
    endpoints = MagicMock()
    endpoints.create_dataset_records = AsyncMock(return_value=["new"])
    dataset = Dataset(id=DATASET_ID, split=split, records=records)
    if split is None and records is None:
        assert await add_dataset_records(endpoints, dataset, [{"payload": {}}]) == ["new"]
        return
    with pytest.raises(ValueError, match="drop 'records' and 'split'"):
        await add_dataset_records(endpoints, dataset, [{"payload": {}}])


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("split", "records", "error"),
    [
        ("tset", None, "has no record with properties.split = 'tset'"),
        ("tset", 5, "has no record with properties.split = 'tset'"),
        ("test", RecordRange(offset=80), "has 80 records in the split 'test': offset 80 selects none"),
        (None, RecordRange(offset=400), "has 400 records: offset 400 selects none"),
    ],
)
async def test_selection_errors(split: str | None, records: int | RecordRange | None, error: str) -> None:
    with pytest.raises(ValueError, match=error):
        await _resolve(Dataset(id=DATASET_ID, split=split, records=records))
