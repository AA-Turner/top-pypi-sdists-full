"""Tolerant Python SKU response hydration on wire/schema drift."""

from __future__ import annotations

from typing import Literal

import httpx
import pytest
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from conftest import json_response, make_sync_client
from getanyapi import AnyAPIError, NotFoundError, unwrap
from getanyapi._hydrate import (
    hydrate_model,
    parse_bare_run_result,
    parse_run_result,
)
from getanyapi.types import OutputFound, OutputNotFound


class _NestedItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    item_id: str = Field(alias="itemId")
    units_sold: int = Field(alias="unitsSold")
    status: Literal["active", "paused"] | str = "active"


class _SampleData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    total_count: int = Field(alias="totalCount")
    primary: _NestedItem
    items: list[_NestedItem]
    next_cursor: str | None = Field(default=None, alias="nextCursor")


class _ClosedData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    cls: str
    score: int


def _envelope(
    data: object, *, found: bool = True, **extra: object
) -> dict[str, object]:
    out: dict[str, object] = (
        {"found": True, "data": data} if found else {"found": False, "data": None}
    )
    return {
        "output": out,
        "provider": "AnyAPI",
        "costUsd": 0.002,
        "items": 2,
        "replayed": False,
        **extra,
    }


def test_valid_payload_takes_fast_path_and_preserves_extra() -> None:
    raw = _envelope(
        {
            "totalCount": 2,
            "primary": {"itemId": "p1", "unitsSold": 5, "status": "archived"},
            "items": [
                {"itemId": "i1", "unitsSold": 10, "extraKey": "kept"},
                {"itemId": "i2", "unitsSold": 20},
            ],
            "nextCursor": "c1",
            "topDataExtra": True,
        },
        topEnvExtra="env",
    )
    result = parse_run_result(raw, _SampleData)
    assert isinstance(result.output, OutputFound)
    data = unwrap(result)
    assert data.total_count == 2
    # Open output enum accepts an unseen value without hitting fallback.
    assert data.primary.status == "archived"
    assert data.items[0].units_sold == 10
    assert data.items[0].model_extra == {"extraKey": "kept"}
    assert data.model_extra == {"topDataExtra": True}
    assert result.model_extra == {"topEnvExtra": "env"}


def test_drifted_required_null_missing_and_type_change_do_not_crash() -> None:
    raw = _envelope(
        {
            "totalCount": "20+",
            "primary": {"itemId": "p1", "unitsSold": None, "bonusField": 7},
            "items": [
                {"itemId": "good", "unitsSold": 42},
                {"itemId": "drifted-null", "unitsSold": None, "extraTag": "x"},
                {"itemId": "drifted-missing"},
            ],
            "unseenDataKey": "preserved",
        },
        envExtra="kept",
    )
    result = parse_run_result(raw, _SampleData)
    assert isinstance(result.output, OutputFound)
    assert result.cost_usd == 0.002
    assert result.model_extra == {"envExtra": "kept"}

    data = result.output.data
    assert data.total_count == "20+"  # type: ignore[comparison-overlap]
    assert data.model_extra == {"unseenDataKey": "preserved"}

    # Nested primary hydrated tolerantly with alias mapping + extra preserved.
    assert isinstance(data.primary, _NestedItem)
    assert data.primary.item_id == "p1"
    assert data.primary.units_sold is None  # type: ignore[unreachable]
    assert data.primary.model_extra == {"bonusField": 7}

    # Valid sibling item got full Pydantic validation; drifted items still hydrated.
    assert [it.item_id for it in data.items] == [
        "good",
        "drifted-null",
        "drifted-missing",
    ]
    assert data.items[0].units_sold == 42
    assert data.items[1].units_sold is None
    assert data.items[1].model_extra == {"extraTag": "x"}
    assert data.items[2].units_sold is None
    assert "units_sold" not in data.items[2].model_fields_set


def test_bare_result_hydrates_tolerantly_on_drift() -> None:
    raw = {
        "output": {
            "cls": "ok",
            "score": "not-an-int",
            "unknownClosedField": 99,
        },
        "provider": "AnyAPI",
        "costUsd": 0.01,
        "items": 1,
        "replayed": False,
        "topExtra": "yes",
    }
    result = parse_bare_run_result(raw, _ClosedData)
    assert result.output.cls == "ok"
    assert result.output.score == "not-an-int"  # type: ignore[comparison-overlap]
    # Closed model ignores extra keys instead of crashing on _fields_set/cls names.
    assert result.output.model_extra is None
    assert result.model_extra == {"topExtra": "yes"}


def test_hydrate_model_handles_reserved_extra_keys_and_non_dict_values() -> None:
    hydrated = hydrate_model(
        _NestedItem,
        {"itemId": "x", "unitsSold": None, "_fields_set": "from-wire"},
    )
    assert hydrated.item_id == "x"
    assert hydrated.units_sold is None
    assert hydrated.model_extra == {"_fields_set": "from-wire"}
    # Non-dict value (e.g. None in nullable item list) passes through without crashing.
    assert hydrate_model(_NestedItem, None) is None


def test_not_found_and_envelope_errors_remain_enforced() -> None:
    not_found = parse_run_result(_envelope(None, found=False), _SampleData)
    assert isinstance(not_found.output, OutputNotFound)

    # Unretained idempotent replay must still raise AnyAPIError (not ValidationError).
    with pytest.raises(AnyAPIError) as exc:
        parse_run_result(
            {
                "output": None,
                "provider": "AnyAPI",
                "costUsd": 0.001,
                "items": 1,
                "replayed": True,
            },
            _SampleData,
        )
    assert "was not retained" in str(exc.value)
    assert not isinstance(exc.value, NotFoundError)

    # Missing required envelope field `items` must still raise ValidationError.
    with pytest.raises(ValidationError):
        parse_run_result(
            {
                "output": {"found": True, "data": {"totalCount": "bad"}},
                "provider": "AnyAPI",
                "costUsd": 0.001,
                "replayed": False,
            },
            _SampleData,
        )

    # found:true with null or non-object data violates the envelope contract.
    with pytest.raises(ValidationError):
        parse_run_result(_envelope(None, found=True), _SampleData)
    with pytest.raises(ValidationError):
        parse_run_result(_envelope("not-an-object", found=True), _SampleData)
    with pytest.raises(ValidationError):
        parse_bare_run_result(
            {
                "output": "not-an-object",
                "provider": "AnyAPI",
                "costUsd": 0.001,
                "items": 1,
                "replayed": False,
            },
            _ClosedData,
        )


def test_generated_typed_method_survives_drifted_wire_response() -> None:
    drifted = {
        "output": {
            "found": True,
            "data": {
                "items": [
                    {
                        "reviewer": "Alice",
                        "rating": "five",
                        "helpfulVotes": "lots",
                        "newUpstreamField": "hello",
                    }
                ],
                "nextCursor": None,
            },
        },
        "provider": "AnyAPI",
        "costUsd": 0.002,
        "items": 1,
        "replayed": False,
    }

    def respond(_req: httpx.Request) -> httpx.Response:
        return json_response(200, drifted)

    client, _ = make_sync_client(respond)
    res = client.amazon.reviews(product="B07FZ8S74R")
    data = unwrap(res)
    assert len(data.items) == 1
    assert data.items[0].reviewer == "Alice"
    assert data.items[0].rating == "five"  # type: ignore[comparison-overlap]
    assert data.items[0].helpful_votes == "lots"  # type: ignore[comparison-overlap]
    assert data.items[0].model_extra == {"newUpstreamField": "hello"}
