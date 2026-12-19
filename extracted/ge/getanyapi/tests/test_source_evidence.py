"""describe() reads each source's measured fills and observed capabilities."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any, cast

import pytest

from conftest import json_response, make_sync_client
from getanyapi import CatalogEntry

GOLDEN = json.loads(
    (Path(__file__).parents[3] / "testdata" / "discovery-v1.json").read_text()
)

FILLS: dict[str, Any] = {
    "window": "30d",
    "since": "2026-12-09",
    "unit": "record",
    "records": 4834519,
    "fields": [
        {"field": "link", "records": 4834519, "filled": 4834519},
        {"field": "currency", "records": 4834519, "filled": 0},
    ],
}

OBSERVED: dict[str, Any] = {
    "window": "30d",
    "since": "2026-12-19",
    "capabilities": [
        {"capability": "page_depth", "bucket": "1", "attempts": 128, "matched": 116},
        {
            "capability": "page_depth",
            "condition": "has_site_operator",
            "bucket": "1",
            "attempts": 255,
            "matched": 60,
        },
        {"capability": "redirect_links", "attempts": 177, "matched": 50},
        {"capability": "future_measure", "attempts": 9, "matched": 9},
    ],
}


def describe_with(lane0: dict[str, Any]) -> CatalogEntry:
    body = cast("dict[str, Any]", deepcopy(GOLDEN["rest"]["detail"]["linear.data"]))
    body["lanes"][0] = {**body["lanes"][0], **lane0}
    client, _ = make_sync_client(lambda _request: json_response(200, body))
    return cast("CatalogEntry", client.describe("linear.data"))


def test_describe_reads_fills_and_observed_dropping_unknown_names() -> None:
    lane = describe_with({"fills": FILLS, "observed": OBSERVED}).lanes[0]
    assert lane.fills is not None
    assert lane.fills.model_dump(by_alias=True) == FILLS
    assert lane.observed is not None
    assert lane.observed.model_dump(exclude_none=True) == {
        **OBSERVED,
        "capabilities": OBSERVED["capabilities"][:3],
    }


def test_describe_leaves_absent_or_null_evidence_as_none() -> None:
    entry = describe_with({"fills": None})
    assert entry.lanes[0].fills is None
    assert entry.lanes[0].observed is None
    assert entry.lanes[1].observed is None


@pytest.mark.parametrize(
    "lane0",
    [
        {"fills": {**FILLS, "records": "many"}},
        {
            "observed": {
                **OBSERVED,
                "capabilities": [
                    {"capability": "page_depth", "attempts": -1, "matched": 0}
                ],
            }
        },
    ],
)
def test_describe_rejects_malformed_known_shape(lane0: dict[str, Any]) -> None:
    with pytest.raises(ValueError):
        describe_with(lane0)
