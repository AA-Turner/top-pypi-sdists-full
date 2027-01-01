import math
from datetime import date, datetime
from decimal import Decimal

import pandas as pd
from pydantic import JsonValue, TypeAdapter

from elementary_runtime.protocol.limits import (
    MAX_ID_LENGTH,
    MAX_NON_EMPTY_STR_LENGTH,
    MAX_SAMPLE_COLUMNS,
)
from elementary_runtime.protocol.tasks.sql_query import (
    ResultSample,
    SampleColumnType,
    SampleHeader,
)

_ROWS_ADAPTER = TypeAdapter(list[dict[str, JsonValue]])


def encode_sample(
    df: pd.DataFrame,
    *,
    max_result_bytes: int | None,
) -> ResultSample:
    df = _drop_overflow_columns(df)
    headers = _build_headers(df)
    rows = _get_rows_within_budget(
        _build_rows(df, [header.id for header in headers]),
        max_result_bytes,
    )
    return ResultSample(headers=headers, rows=rows)


def _drop_overflow_columns(df: pd.DataFrame) -> pd.DataFrame:
    if len(df.columns) <= MAX_SAMPLE_COLUMNS:
        return df
    kept = df.iloc[:, :MAX_SAMPLE_COLUMNS]
    if not isinstance(kept, pd.DataFrame):
        raise TypeError("column slice must be a dataframe")
    return kept


def _build_headers(df: pd.DataFrame) -> list[SampleHeader]:
    used_ids: set[str] = set()
    headers: list[SampleHeader] = []
    for index, name in enumerate(df.columns):
        header_id = _get_header_id(name, index, used_ids)
        headers.append(
            SampleHeader(
                id=header_id,
                display_name=_get_display_name(name, header_id),
                type=_get_column_type(df.iloc[:, index]),
            )
        )
    return headers


def _get_header_id(name: object, index: int, used: set[str]) -> str:
    text = str(name).strip()
    base = (text or f"column_{index + 1}")[:MAX_ID_LENGTH]
    candidate = base
    suffix_number = 2
    while candidate in used:
        suffix = f"_{suffix_number}"
        candidate = f"{base[: MAX_ID_LENGTH - len(suffix)]}{suffix}"
        suffix_number += 1
    used.add(candidate)
    return candidate


def _get_display_name(name: object, header_id: str) -> str:
    text = str(name).strip() or header_id
    return text[:MAX_NON_EMPTY_STR_LENGTH]


def _get_column_type(series: pd.Series) -> SampleColumnType:
    if series.empty:
        return SampleColumnType.STR
    if pd.api.types.is_datetime64_any_dtype(series):
        return SampleColumnType.TIMESTAMP
    if pd.api.types.is_bool_dtype(series) or _has_only_values(series, (bool,)):
        return SampleColumnType.BOOL
    if pd.api.types.is_integer_dtype(series):
        return SampleColumnType.INT
    if pd.api.types.is_float_dtype(series) or _has_only_values(series, (Decimal,)):
        return SampleColumnType.FLOAT
    if _is_date_column(series):
        return SampleColumnType.DATE
    return SampleColumnType.STR


def _has_only_values(series: pd.Series, types: tuple[type, ...]) -> bool:
    saw_value = False
    for value in series:
        if _is_missing(value):
            continue
        if not isinstance(value, types):
            return False
        saw_value = True
    return saw_value


def _is_date_column(series: pd.Series) -> bool:
    saw_date = False
    for value in series:
        if _is_missing(value):
            continue
        if isinstance(value, datetime) or not isinstance(value, date):
            return False
        saw_date = True
    return saw_date


def _build_rows(
    df: pd.DataFrame,
    header_ids: list[str],
) -> list[dict[str, JsonValue]]:
    rows: list[dict[str, JsonValue]] = []
    for row_index in range(len(df)):
        rows.append(
            {
                header_id: _get_json_safe_value(df.iat[row_index, column_index])
                for column_index, header_id in enumerate(header_ids)
            }
        )
    return rows


def _get_rows_within_budget(
    rows: list[dict[str, JsonValue]],
    max_result_bytes: int | None,
) -> list[dict[str, JsonValue]]:
    if (
        max_result_bytes is None
        or not rows
        or _get_encoded_size(rows) <= max_result_bytes
    ):
        return rows
    low = 0
    high = len(rows) - 1
    kept = 0
    while low <= high:
        mid = (low + high) // 2
        if _get_encoded_size(rows[: mid + 1]) <= max_result_bytes:
            kept = mid + 1
            low = mid + 1
        else:
            high = mid - 1
    return rows[:kept]


def _get_encoded_size(rows: list[dict[str, JsonValue]]) -> int:
    return len(_ROWS_ADAPTER.dump_json(rows))


def _get_json_safe_value(value: object) -> JsonValue:
    if value is None or _is_missing(value):
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            return None
        return value
    if isinstance(value, str):
        return value
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, Decimal):
        number = float(value)
        if not math.isfinite(number):
            return None
        return number
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    item = getattr(value, "item", None)
    if type(value).__module__ == "numpy" and callable(item):
        return _get_json_safe_value(item())
    return str(value)


def _is_missing(value: object) -> bool:
    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):
        return False
