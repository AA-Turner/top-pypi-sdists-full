from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.tld_category import TldCategory

T = TypeVar("T", bound="AdminTldCategory")


@_attrs_define
class AdminTldCategory:
    """
    Attributes:
        category (TldCategory): The registry family a TLD belongs to. Its job is **bulk pricing** (a markup per family,
            overridden per TLD); it is also the axis the staff catalogue groups by.

            `premium` is deliberately not a member: `is_premium` already says a TLD is quoted live per name, and modelling
            that twice would make a row that contradicts itself expressible.
        label (str): Human-readable family name.
        margin_bps (int | None): The family's markup, or `null` when no rule is set and its TLDs use the platform
            default. `null` rather than the default's number, because rendering the number would make the reset control look
            as though it had already been used.
        tld_count (int): How many extensions this markup governs. It is what makes the knob legible — "35% across 912
            ccTLDs" says what a change is about to do; a bare percentage does not.
    """

    category: TldCategory
    label: str
    margin_bps: int | None
    tld_count: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        category = self.category.value

        label = self.label

        margin_bps: int | None
        margin_bps = self.margin_bps

        tld_count = self.tld_count

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "category": category,
                "label": label,
                "margin_bps": margin_bps,
                "tld_count": tld_count,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        category = TldCategory(d.pop("category"))

        label = d.pop("label")

        def _parse_margin_bps(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        margin_bps = _parse_margin_bps(d.pop("margin_bps"))

        tld_count = d.pop("tld_count")

        admin_tld_category = cls(
            category=category,
            label=label,
            margin_bps=margin_bps,
            tld_count=tld_count,
        )

        admin_tld_category.additional_properties = d
        return admin_tld_category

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
