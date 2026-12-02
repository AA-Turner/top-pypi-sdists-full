import json
from collections.abc import Awaitable, Iterator, Mapping, Sequence
from typing import Any

from mistralai.client.models import CreateDatasetRecordRequest, DatasetRecord
from pydantic import TypeAdapter
from pydantic.types import JsonValue

# Generic type alias for sync or async return values
type MaybeAwaitable[T] = T | Awaitable[T]

_any_adapter = TypeAdapter(Any)


async def maybe_await[T](value: T | Awaitable[T]) -> T:
    """Await value if it's awaitable, otherwise return it directly."""
    if isinstance(value, Awaitable):
        return await value
    return value


def serialize_for_json(value: Any) -> JsonValue:
    # dump_python returns Any because it serves both mode="python" and mode="json";
    # with mode="json" the output is always JSON-compatible.
    return _any_adapter.dump_python(value, mode="json", fallback=lambda v: str(v))  # type: ignore[no-any-return]


def get_serializable_value_preview(value: Any, max_length: int = 300) -> str:
    try:
        res = value if isinstance(value, str) else json.dumps(value)
    except (TypeError, ValueError):
        res = repr(value)
    if len(res) <= max_length:
        return res
    return res[:max_length] + "..."


# Dataset record batches (pure, so workflow code can use them too).
# The API takes up to 100 records and 10 MB per request; the byte budget leaves room for the envelope.
DATASET_RECORDS_BATCH_SIZE = 100
DATASET_RECORDS_BATCH_BYTES = 9_000_000

# A record's payload, or a client model that also carries its properties.
type DatasetRecordInput = Mapping[str, Any] | CreateDatasetRecordRequest | DatasetRecord


def dataset_records_batches(records: Sequence[dict[str, Any]], max_bytes: int) -> Iterator[list[dict[str, Any]]]:
    """Split records into batches of at most 100 records and about ``max_bytes`` of JSON.

    A record larger than ``max_bytes`` gets a batch of its own, and the API decides.
    """
    batch: list[dict[str, Any]] = []
    batch_bytes = 0
    for record in records:
        record_bytes = len(json.dumps(record).encode())
        if batch and (len(batch) == DATASET_RECORDS_BATCH_SIZE or batch_bytes + record_bytes > max_bytes):
            yield batch
            batch, batch_bytes = [], 0
        batch.append(record)
        batch_bytes += record_bytes
    if batch:
        yield batch


def dataset_record_requests(records: Sequence[DatasetRecordInput], record_ids: Sequence[str]) -> list[dict[str, Any]]:
    """Build the API's record bodies: each payload with its ID, and its properties when the record has some."""
    if len(record_ids) != len(records):
        msg = "record_ids length must match records length"
        raise ValueError(msg)
    return [_dataset_record_request(record_id, record) for record_id, record in zip(record_ids, records, strict=True)]


def _dataset_record_request(record_id: str, record: DatasetRecordInput) -> dict[str, Any]:
    if isinstance(record, CreateDatasetRecordRequest):
        request = _payload_request(record_id, record.payload, record.properties)
        # Absent from mistralai 2.x before the field was added.
        source = getattr(record, "source", None)
        if source is not None:
            request["source"] = source
        return request
    if isinstance(record, DatasetRecord):
        # A copy: the bulk endpoint refuses most stored sources (EXPLORER, UPLOADED_FILE...), so it is
        # added as a direct input, under a new ID.
        return _payload_request(record_id, record.payload, record.properties)
    if not isinstance(record, Mapping):
        msg = (
            "Each dataset record must be a mapping (its payload), a CreateDatasetRecordRequest or a DatasetRecord,"
            f" got {type(record).__name__}"
        )
        raise TypeError(msg)
    return _payload_request(record_id, record, None)


def _payload_request(
    record_id: str, payload: Mapping[str, Any], properties: Mapping[str, Any] | None
) -> dict[str, Any]:
    request: dict[str, Any] = {"id": record_id, "payload": serialize_for_json(dict(payload))}
    if properties:
        request["properties"] = serialize_for_json(dict(properties))
    return request
