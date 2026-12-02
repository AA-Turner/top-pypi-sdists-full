from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="AccountBoostSiteCounts")


@_attrs_define
class AccountBoostSiteCounts:
    """
    Attributes:
        standard (int):
        heavy (int):
    """

    standard: int
    heavy: int

    def to_dict(self) -> dict[str, Any]:
        standard = self.standard

        heavy = self.heavy

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "standard": standard,
                "heavy": heavy,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        standard = d.pop("standard")

        heavy = d.pop("heavy")

        account_boost_site_counts = cls(
            standard=standard,
            heavy=heavy,
        )

        return account_boost_site_counts
