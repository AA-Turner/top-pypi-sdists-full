from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="WordPressAllowance")


@_attrs_define
class WordPressAllowance:
    """One countable resource. ⛔ **Three states, not two.** `limit: null, unlimited: false` is *no ceiling is stated*;
    `unlimited: true` is *the plan sells this as unlimited*, which is what the platform's `INF` and the catalogue's `-1`
    both mean; a number is a number. `used: null` is *nobody has measured*, which is not zero.

    ⛔ A client must draw a meter **only** when `limit` is a number. A bar with no ceiling is either always empty or
    always full, and both are lies.

        Attributes:
            used (int | None): MB for disk and bandwidth. Null when nothing has measured it.
            limit (int | None): The **enforced** ceiling where the platform states one, otherwise the plan's grant — the
                enforced number is the one that will actually refuse a write.
            unlimited (bool): The plan sells this as unlimited. ⛔ Always `false` when an enforced ceiling exists: a kernel
                quota is a number, not a selling point.
    """

    used: int | None
    limit: int | None
    unlimited: bool

    def to_dict(self) -> dict[str, Any]:
        used: int | None
        used = self.used

        limit: int | None
        limit = self.limit

        unlimited = self.unlimited

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "used": used,
                "limit": limit,
                "unlimited": unlimited,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_used(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        used = _parse_used(d.pop("used"))

        def _parse_limit(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        limit = _parse_limit(d.pop("limit"))

        unlimited = d.pop("unlimited")

        word_press_allowance = cls(
            used=used,
            limit=limit,
            unlimited=unlimited,
        )

        return word_press_allowance
