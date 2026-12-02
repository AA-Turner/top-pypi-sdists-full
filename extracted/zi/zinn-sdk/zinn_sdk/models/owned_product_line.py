from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="OwnedProductLine")


@_attrs_define
class OwnedProductLine:
    """One product line an organization has, or has had, something on.

    ⛔ Deliberately **not** a `ProductLine`. That schema carries `description`, `included_features` and
    `default_entitlements` — sales copy for a line somebody is choosing. This answers *"which of my things may I filter
    by"*, so it carries only what a filter can use. It would also force invented entitlements for a line we have since
    retired, which is a lie a client cannot see through.

        Attributes:
            code (str): The line code, as `Site.product_line` and the `product_line` filter use it. Example: footprint_free.
            name (str): The catalogue display name, or `""` when the line is no longer in the catalogue (`Site.product_line`
                is a plain code column, so a code can outlive its row). A client localises `code` first and falls back to this;
                `""` means *humanise the code*, never *this line has no name*. Such a line is served rather than dropped —
                dropping it would silently remove a filter the customer needs, and the only symptom would be a shorter list.
                Example: Footprint-Free Hosting.
    """

    code: str
    name: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        name = self.name

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "name": name,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        name = d.pop("name")

        owned_product_line = cls(
            code=code,
            name=name,
        )

        owned_product_line.additional_properties = d
        return owned_product_line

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
