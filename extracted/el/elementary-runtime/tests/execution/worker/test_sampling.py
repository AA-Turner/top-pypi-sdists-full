from datetime import date, datetime
from decimal import Decimal

import numpy as np
import pandas as pd
from pydantic import JsonValue, TypeAdapter

from elementary_runtime.execution.worker.sampling import encode_sample
from elementary_runtime.protocol.limits import MAX_SAMPLE_COLUMNS
from elementary_runtime.protocol.tasks.sql_query import SampleColumnType


def test_encodes_json_safe_values() -> None:
    frame = pd.DataFrame(
        {
            "i": [3],
            "ok": [True],
            "name": ["ok"],
            "nan": [float("nan")],
            "inf": [float("inf")],
            "when": [datetime(2024, 1, 2, 3, 4, 5)],
            "day": [date(2024, 1, 2)],
            "amount": [Decimal("1.5")],
            "raw": [b"abc"],
            "n": [np.int64(7)],
        }
    )
    sample = encode_sample(frame, max_result_bytes=1_000_000)
    assert sample is not None
    row = sample.rows[0]
    assert row["i"] == 3
    assert row["ok"] is True
    assert row["name"] == "ok"
    assert row["nan"] is None
    assert row["inf"] is None
    assert row["when"] == "2024-01-02T03:04:05"
    assert row["day"] == "2024-01-02"
    assert row["amount"] == 1.5
    assert row["raw"] == "abc"
    assert row["n"] == 7


def test_header_types() -> None:
    frame = pd.DataFrame(
        {
            "id": [1],
            "amount": [1.5],
            "ok": [True],
            "name": ["a"],
            "ts": [pd.Timestamp("2024-01-02")],
            "day": [date(2024, 1, 2)],
        }
    )
    sample = encode_sample(frame, max_result_bytes=1_000_000)
    assert sample is not None
    assert [header.type for header in sample.headers] == [
        SampleColumnType.INT,
        SampleColumnType.FLOAT,
        SampleColumnType.BOOL,
        SampleColumnType.STR,
        SampleColumnType.TIMESTAMP,
        SampleColumnType.DATE,
    ]


def test_empty_frame_defaults_to_str() -> None:
    frame = pd.DataFrame(columns=["id"])
    sample = encode_sample(frame, max_result_bytes=1_000_000)
    assert sample is not None
    assert sample.headers[0].type is SampleColumnType.STR
    assert sample.rows == []


def test_duplicate_and_blank_column_names() -> None:
    frame = pd.DataFrame([[1, 2, 3]], columns=["id", "id", ""])
    sample = encode_sample(frame, max_result_bytes=1_000_000)
    assert sample is not None
    assert [header.id for header in sample.headers] == ["id", "id_2", "column_3"]
    assert sample.rows == [{"id": 1, "id_2": 2, "column_3": 3}]


def test_byte_budget_drops_trailing_rows() -> None:
    frame = pd.DataFrame({"name": ["a" * 100, "b" * 100]})
    one_row = encode_sample(frame.head(1), max_result_bytes=None)
    budget = len(TypeAdapter(list[dict[str, JsonValue]]).dump_json(one_row.rows))
    sample = encode_sample(frame, max_result_bytes=budget)
    assert len(sample.rows) == 1
    assert sample.rows[0]["name"] == "a" * 100


def test_column_name_does_not_consume_the_row_budget() -> None:
    name = "n" * 200
    frame = pd.DataFrame({name: ["a"]})
    sample = encode_sample(frame, max_result_bytes=None)
    row_bytes = len(TypeAdapter(list[dict[str, JsonValue]]).dump_json(sample.rows))
    kept = encode_sample(frame, max_result_bytes=row_bytes)
    assert kept.rows == sample.rows
    assert len(kept.model_dump_json().encode("utf-8")) > row_bytes


def test_overflow_columns_are_dropped() -> None:
    total = MAX_SAMPLE_COLUMNS + 2
    columns = [f"c{index}" for index in range(total)]
    frame = pd.DataFrame([[index for index in range(total)]], columns=columns)
    sample = encode_sample(frame, max_result_bytes=None)
    assert sample is not None
    assert [header.id for header in sample.headers] == columns[:MAX_SAMPLE_COLUMNS]
    assert set(sample.rows[0]) == set(columns[:MAX_SAMPLE_COLUMNS])


def test_decimal_column_is_float() -> None:
    frame = pd.DataFrame({"amount": [Decimal("1.5"), None]})
    sample = encode_sample(frame, max_result_bytes=None)
    assert sample.headers[0].type is SampleColumnType.FLOAT


def test_nullable_bool_column_is_bool() -> None:
    frame = pd.DataFrame({"ok": [True, None]})
    sample = encode_sample(frame, max_result_bytes=None)
    assert sample.headers[0].type is SampleColumnType.BOOL


def test_mixed_object_column_stays_str() -> None:
    frame = pd.DataFrame({"value": [Decimal("1.5"), "text"]})
    sample = encode_sample(frame, max_result_bytes=None)
    assert sample.headers[0].type is SampleColumnType.STR


def test_unset_byte_budget_keeps_every_row() -> None:
    frame = pd.DataFrame({"name": ["a" * 100, "b" * 100]})
    sample = encode_sample(frame, max_result_bytes=None)
    assert sample is not None
    assert len(sample.rows) == 2
