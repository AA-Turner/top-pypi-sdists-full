import sqlite3
import threading
import uuid
from collections.abc import Generator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

import msgspec

from uncountable.integration.ot_connector.measurement_buffer_rows import (
    BufferedMeasurement,
    BufferedRequest,
    DatasetKey,
    buffered_measurement_row,
    build_requests,
    parse_dataset_key,
    to_epoch_microseconds,
)
from uncountable.integration.ot_connector.measurement_buffer_schema import (
    setup_measurement_buffer_schema,
)

DEFAULT_MEASUREMENT_BUFFER_PATH = Path("/data/ot-connector/measurement-buffer.sqlite3")
MAX_PENDING_MEASUREMENTS = 10_000
MAX_PARKED_MEASUREMENTS = 10_000
MAX_MEASUREMENTS_PER_REQUEST = 1_000
BUSY_TIMEOUT_SECONDS = 30.0
UNASSIGNED_ROWS_QUERY = "SELECT * FROM buffered_measurements WHERE connector_key = ? AND request_key IS NULL ORDER BY id"
ASSIGNED_ROWS_QUERY = "SELECT * FROM buffered_measurements WHERE connector_key = ? AND request_key IS NOT NULL AND parked_reason IS NULL ORDER BY id"


class MeasurementBufferOverflowError(Exception):
    pass


class MeasurementBufferCounts(msgspec.Struct, kw_only=True, frozen=True):
    pending: int
    parked: int
    overflow_rejected_measurements: int


class MeasurementBuffer:
    _connection: sqlite3.Connection
    _connector_key: str
    _lock: threading.Lock
    _overflow_rejected_measurements: int

    def __init__(self, *, path: Path, connector_key: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._connection = sqlite3.connect(
            path,
            timeout=BUSY_TIMEOUT_SECONDS,
            isolation_level=None,
            check_same_thread=False,
        )
        self._connection.row_factory = sqlite3.Row
        self._connector_key = connector_key
        self._lock = threading.Lock()
        self._overflow_rejected_measurements = 0
        self._connection.execute("PRAGMA journal_mode=WAL")
        with self._write_transaction() as connection:
            setup_measurement_buffer_schema(connection=connection)

    def close(self) -> None:
        with self._lock:
            self._connection.close()

    @contextmanager
    def _write_transaction(self) -> Generator[sqlite3.Connection, None, None]:
        with self._lock, self._connection:
            self._connection.execute("BEGIN IMMEDIATE")
            yield self._connection

    def _select_rows(
        self, *, connection: sqlite3.Connection, query: str
    ) -> list[sqlite3.Row]:
        return connection.execute(
            query,
            (self._connector_key,),
        ).fetchall()

    def append(self, measurements: list[BufferedMeasurement]) -> None:
        rows = [
            buffered_measurement_row(
                connector_key=self._connector_key, buffered=buffered
            )
            for buffered in measurements
        ]
        with self._write_transaction() as connection:
            if (
                self._count_pending(connection=connection) + len(rows)
                > MAX_PENDING_MEASUREMENTS
            ):
                self._overflow_rejected_measurements += len(rows)
                raise MeasurementBufferOverflowError(
                    f"measurement buffer of connector {self._connector_key} holds at most {MAX_PENDING_MEASUREMENTS} pending measurements, rejected a batch of {len(rows)}"
                )
            connection.executemany(
                """
                INSERT INTO buffered_measurements (
                    connector_key, dataset_key_type, dataset_key_value, observed_at_us, value
                ) VALUES (
                    :connector_key, :dataset_key_type, :dataset_key_value, :observed_at_us, :value
                )
                ON CONFLICT (connector_key, dataset_key_type, dataset_key_value, observed_at_us)
                WHERE request_key IS NULL
                DO UPDATE SET value = excluded.value
                """,
                rows,
            )

    def assign_requests(self, *, max_requests: int) -> list[BufferedRequest]:
        with self._write_transaction() as connection:
            rows_by_dataset: dict[DatasetKey, list[sqlite3.Row]] = {}
            for row in self._select_rows(
                connection=connection, query=UNASSIGNED_ROWS_QUERY
            ):
                rows_by_dataset.setdefault(parse_dataset_key(row=row), []).append(row)
            chunks = [
                ordered[start : start + MAX_MEASUREMENTS_PER_REQUEST]
                for ordered in (
                    sorted(rows, key=lambda row: row["observed_at_us"])
                    for rows in rows_by_dataset.values()
                )
                for start in range(0, len(ordered), MAX_MEASUREMENTS_PER_REQUEST)
            ]
            rows_by_request_key = {
                str(uuid.uuid4()): chunk for chunk in chunks[:max_requests]
            }
            connection.executemany(
                "UPDATE buffered_measurements SET request_key = ? WHERE id = ?",
                [
                    (request_key, row["id"])
                    for request_key, rows in rows_by_request_key.items()
                    for row in rows
                ],
            )
        return build_requests(rows_by_request_key=rows_by_request_key)

    def list_assigned_requests(self) -> list[BufferedRequest]:
        rows_by_request_key: dict[str, list[sqlite3.Row]] = {}
        with self._lock:
            for row in self._select_rows(
                connection=self._connection,
                query=ASSIGNED_ROWS_QUERY,
            ):
                rows_by_request_key.setdefault(row["request_key"], []).append(row)
        return build_requests(rows_by_request_key=rows_by_request_key)

    def complete_request(self, *, idempotency_key: str) -> None:
        with self._write_transaction() as connection:
            deleted = connection.execute(
                "DELETE FROM buffered_measurements WHERE connector_key = ? AND request_key = ? AND parked_reason IS NULL",
                (self._connector_key, idempotency_key),
            ).rowcount
            if deleted == 0:
                raise ValueError(f"no assigned measurement request {idempotency_key}")

    def park_request(self, *, idempotency_key: str, reason: str) -> None:
        with self._write_transaction() as connection:
            parked = connection.execute(
                "UPDATE buffered_measurements SET parked_reason = ?, parked_at_us = ? WHERE connector_key = ? AND request_key = ? AND parked_reason IS NULL",
                (
                    reason,
                    to_epoch_microseconds(timestamp=datetime.now(UTC)),
                    self._connector_key,
                    idempotency_key,
                ),
            ).rowcount
            if parked == 0:
                raise ValueError(f"no assigned measurement request {idempotency_key}")
            connection.execute(
                """
                DELETE FROM buffered_measurements WHERE id IN (
                    SELECT id FROM buffered_measurements
                    WHERE connector_key = ? AND parked_reason IS NOT NULL
                    ORDER BY parked_at_us DESC, id DESC
                    LIMIT -1 OFFSET ?
                )
                """,
                (self._connector_key, MAX_PARKED_MEASUREMENTS),
            )

    def _count_pending(self, *, connection: sqlite3.Connection) -> int:
        count: int = connection.execute(
            "SELECT COUNT(*) FROM buffered_measurements WHERE connector_key = ? AND parked_reason IS NULL",
            (self._connector_key,),
        ).fetchone()[0]
        return count

    def counts(self) -> MeasurementBufferCounts:
        with self._lock:
            row = self._connection.execute(
                """
                SELECT
                    COALESCE(SUM(parked_reason IS NULL), 0) AS pending,
                    COALESCE(SUM(parked_reason IS NOT NULL), 0) AS parked
                FROM buffered_measurements WHERE connector_key = ?
                """,
                (self._connector_key,),
            ).fetchone()
            return MeasurementBufferCounts(
                pending=row["pending"],
                parked=row["parked"],
                overflow_rejected_measurements=self._overflow_rejected_measurements,
            )
