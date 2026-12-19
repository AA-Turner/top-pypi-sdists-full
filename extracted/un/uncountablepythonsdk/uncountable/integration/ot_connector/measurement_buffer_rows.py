import sqlite3
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import assert_never

import msgspec

from uncountable.types import dataset_measurements_t, identifier_t

EPOCH = datetime(1970, 1, 1, tzinfo=UTC)
ONE_MICROSECOND = timedelta(microseconds=1)

DatasetKey = identifier_t.IdentifierKeyId | identifier_t.IdentifierKeyRefName


class BufferedMeasurement(msgspec.Struct, kw_only=True, frozen=True):
    dataset_key: DatasetKey
    measurement: dataset_measurements_t.Measurement


class BufferedRequest(msgspec.Struct, kw_only=True, frozen=True):
    idempotency_key: str
    dataset_key: DatasetKey
    measurements: tuple[dataset_measurements_t.Measurement, ...]


def _dataset_key_value(*, dataset_key: DatasetKey) -> str:
    match dataset_key:
        case identifier_t.IdentifierKeyId():
            return str(dataset_key.id)
        case identifier_t.IdentifierKeyRefName():
            return dataset_key.ref_name
        case _:
            assert_never(dataset_key)


def parse_dataset_key(*, row: sqlite3.Row) -> DatasetKey:
    match row["dataset_key_type"]:
        case "id":
            return identifier_t.IdentifierKeyId(id=int(row["dataset_key_value"]))
        case "ref_name":
            return identifier_t.IdentifierKeyRefName(ref_name=row["dataset_key_value"])
        case _:
            raise ValueError(f"unsupported dataset key type {row['dataset_key_type']}")


def to_epoch_microseconds(*, timestamp: datetime) -> int:
    if timestamp.utcoffset() is None:
        raise ValueError("measurement buffer timestamps must be timezone-aware")
    return (timestamp - EPOCH) // ONE_MICROSECOND


def buffered_measurement_row(
    *, connector_key: str, buffered: BufferedMeasurement
) -> dict[str, str | int]:
    return {
        "connector_key": connector_key,
        "dataset_key_type": buffered.dataset_key.type,
        "dataset_key_value": _dataset_key_value(dataset_key=buffered.dataset_key),
        "observed_at_us": to_epoch_microseconds(
            timestamp=buffered.measurement.observation_timestamp
        ),
        "value": str(buffered.measurement.value.value),
    }


def _parse_measurement(*, row: sqlite3.Row) -> dataset_measurements_t.Measurement:
    return dataset_measurements_t.Measurement(
        observation_timestamp=EPOCH + timedelta(microseconds=row["observed_at_us"]),
        value=dataset_measurements_t.NumericMeasurementValue(
            value=Decimal(row["value"])
        ),
    )


def build_requests(
    *,
    rows_by_request_key: dict[str, list[sqlite3.Row]],
) -> list[BufferedRequest]:
    return [
        BufferedRequest(
            idempotency_key=request_key,
            dataset_key=parse_dataset_key(row=rows[0]),
            measurements=tuple(
                _parse_measurement(row=row)
                for row in sorted(rows, key=lambda row: row["observed_at_us"])
            ),
        )
        for request_key, rows in rows_by_request_key.items()
    ]
