"""The upgrade guide lists every removed top-level call the SDK still answers for."""

from __future__ import annotations

from pathlib import Path

import cmpnd

GUIDE = Path(__file__).resolve().parents[1] / "docs" / "upgrading.md"


def test_the_guide_lists_each_removed_call() -> None:
    guide = GUIDE.read_text()
    missing = [name for name in cmpnd._REPLACED_NAMES if f"| `cmpnd.{name}()` |" not in guide]
    assert not missing, f"docs/upgrading.md lacks a row for {missing}"


def test_the_guide_names_the_variable_that_silences_the_warning() -> None:
    from cmpnd_ingest import client_floor

    assert f"{client_floor.SILENCE_ENV}=1" in GUIDE.read_text()
