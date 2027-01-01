from dataclasses import dataclass

import pytest

from elementary_runtime.common.validators import require_unique, require_unique_attr


def test_require_unique_returns_items() -> None:
    assert require_unique(["a", "b"]) == ["a", "b"]


def test_require_unique_rejects_duplicates() -> None:
    with pytest.raises(ValueError, match="unique"):
        require_unique(["a", "a"])


def test_require_unique_attr_returns_items() -> None:
    @dataclass(frozen=True)
    class Item:
        name: str

    items = [Item("a"), Item("b")]
    assert require_unique_attr("name")(items) == items


def test_require_unique_attr_rejects_duplicates() -> None:
    @dataclass(frozen=True)
    class Item:
        name: str

    with pytest.raises(ValueError, match="duplicate name 'a'"):
        require_unique_attr("name")([Item("a"), Item("a")])
