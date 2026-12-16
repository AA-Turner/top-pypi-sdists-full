"""The upgrade guide's table of removed calls matches the SDK, and the guide names the warning's variable."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

import cmpnd

GUIDE = Path(__file__).resolve().parents[1] / "docs" / "upgrading.md"
ROWS = re.findall(r"^\| `cmpnd\.(Client\(\)\.)?(\w+)\(\)` \| (.+) \|$", GUIDE.read_text(), re.MULTILINE)


def test_the_guide_lists_the_removed_calls() -> None:
    assert len(ROWS) == 11


@pytest.mark.parametrize(("on_client", "name", "replacement"), ROWS)
def test_a_removed_call_is_gone_and_its_replacement_exists(on_client: str, name: str, replacement: str) -> None:
    assert not hasattr(cmpnd.Client if on_client else cmpnd, name)
    methods = re.findall(r"cmpnd\.Client\(\)\.(\w+)\(", replacement)
    assert methods
    for method in methods:
        assert callable(getattr(cmpnd.Client, method))


def test_the_guide_names_the_variable_that_silences_the_warning() -> None:
    from cmpnd_ingest import client_floor

    assert f"{client_floor.SILENCE_ENV}=1" in GUIDE.read_text()
