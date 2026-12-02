from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from mistralai.evaluations._datasets import resolve_dataset
from mistralai.evaluations.models import Dataset

DATASET_ID = "018f879d-20cd-7e9f-a1bc-2f4f08b6f170"


def _dataset_client() -> tuple[MagicMock, AsyncMock, AsyncMock]:
    fetch_dataset = AsyncMock(return_value=SimpleNamespace(id=DATASET_ID))
    list_records = AsyncMock(
        return_value=SimpleNamespace(
            records=SimpleNamespace(
                count=1,
                results=[SimpleNamespace(id="record-1", payload={"text": "hello"})],
                next=None,
            )
        )
    )
    client = MagicMock()
    client.beta.observability.datasets.fetch_async = fetch_dataset
    client.beta.observability.datasets.list_records_async = list_records
    return client, fetch_dataset, list_records


@pytest.mark.asyncio
async def test_resolve_dataset_preserves_id_lookup() -> None:
    client, fetch_dataset, list_records = _dataset_client()

    resolved = await resolve_dataset(client, Dataset(id=DATASET_ID))

    fetch_dataset.assert_not_awaited()
    list_records.assert_awaited_once_with(dataset_id=DATASET_ID, page_size=100, page=1)
    assert resolved.dataset_id == DATASET_ID


@pytest.mark.asyncio
async def test_resolve_dataset_fetches_slug_and_uses_canonical_id() -> None:
    client, fetch_dataset, list_records = _dataset_client()

    resolved = await resolve_dataset(client, Dataset(slug="customer-support-golden-set"))

    fetch_dataset.assert_awaited_once_with(dataset_id="customer-support-golden-set")
    list_records.assert_awaited_once_with(dataset_id=DATASET_ID, page_size=100, page=1)
    assert resolved.dataset_id == DATASET_ID
