from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="TldCategoryMarginUpdate")


@_attrs_define
class TldCategoryMarginUpdate:
    """
    Attributes:
        margin_bps (int | None): Basis points on registrar wholesale, or `null` to delete the rule. Required and
            nullable rather than optional: "absent" and "null" meaning different things on a form where the user cleared a
            box is how a reset button silently does nothing.
    """

    margin_bps: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        margin_bps: int | None
        margin_bps = self.margin_bps

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "margin_bps": margin_bps,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_margin_bps(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        margin_bps = _parse_margin_bps(d.pop("margin_bps"))

        tld_category_margin_update = cls(
            margin_bps=margin_bps,
        )

        tld_category_margin_update.additional_properties = d
        return tld_category_margin_update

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
