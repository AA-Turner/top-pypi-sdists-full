from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PartnerCapabilitiesSiteMovesPlansItem")


@_attrs_define
class PartnerCapabilitiesSiteMovesPlansItem:
    """
    Attributes:
        code (str):
        product_line (str):
        importable (bool):
        apps (list[str]):
    """

    code: str
    product_line: str
    importable: bool
    apps: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        product_line = self.product_line

        importable = self.importable

        apps = self.apps

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "product_line": product_line,
                "importable": importable,
                "apps": apps,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        product_line = d.pop("product_line")

        importable = d.pop("importable")

        apps = cast(list[str], d.pop("apps"))

        partner_capabilities_site_moves_plans_item = cls(
            code=code,
            product_line=product_line,
            importable=importable,
            apps=apps,
        )

        partner_capabilities_site_moves_plans_item.additional_properties = d
        return partner_capabilities_site_moves_plans_item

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
