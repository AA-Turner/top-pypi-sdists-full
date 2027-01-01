"""The Python core's copy of the platform's contracts (`olyzon._core.contracts`)
against `sdk/fixtures/contracts.json`, which the TypeScript tests check against
`@olyzon-tv/contracts` and `@olyzon-tv/dpop` (shady-packages)."""

from __future__ import annotations

import json
from pathlib import Path

from olyzon._core import contracts

FIXTURES = json.loads(
    (Path(__file__).parents[2] / "fixtures" / "contracts.json").read_text("utf-8")
)


def test_the_platforms_names_and_headers() -> None:
    for name, value in {**FIXTURES["constants"], **FIXTURES["headers"]}.items():
        assert getattr(contracts, name) == value, name
