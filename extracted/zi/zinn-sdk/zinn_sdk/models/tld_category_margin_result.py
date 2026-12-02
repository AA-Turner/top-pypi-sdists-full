from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.tld_category import TldCategory

T = TypeVar("T", bound="TldCategoryMarginResult")


@_attrs_define
class TldCategoryMarginResult:
    """
    Attributes:
        category (TldCategory): The registry family a TLD belongs to. Its job is **bulk pricing** (a markup per family,
            overridden per TLD); it is also the axis the staff catalogue groups by.

            `premium` is deliberately not a member: `is_premium` already says a TLD is quoted live per name, and modelling
            that twice would make a row that contradicts itself expressible.
        margin_bps (int | None):
        rows_repriced (int): Price rows this change actually moved. Legitimately `0` when every extension in the
            category carries its own override — returned rather than inferred from a spinner stopping, because those two
            outcomes are indistinguishable otherwise.
        tld_count (int):
    """

    category: TldCategory
    margin_bps: int | None
    rows_repriced: int
    tld_count: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        category = self.category.value

        margin_bps: int | None
        margin_bps = self.margin_bps

        rows_repriced = self.rows_repriced

        tld_count = self.tld_count

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "category": category,
                "margin_bps": margin_bps,
                "rows_repriced": rows_repriced,
                "tld_count": tld_count,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        category = TldCategory(d.pop("category"))

        def _parse_margin_bps(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        margin_bps = _parse_margin_bps(d.pop("margin_bps"))

        rows_repriced = d.pop("rows_repriced")

        tld_count = d.pop("tld_count")

        tld_category_margin_result = cls(
            category=category,
            margin_bps=margin_bps,
            rows_repriced=rows_repriced,
            tld_count=tld_count,
        )

        tld_category_margin_result.additional_properties = d
        return tld_category_margin_result

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
