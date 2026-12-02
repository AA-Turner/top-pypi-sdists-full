from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="HeldInvoicePreviewLinesItem")


@_attrs_define
class HeldInvoicePreviewLinesItem:
    """
    Attributes:
        description (str):
        treatment (str):
        rate_bps (int):
        tax_return (str):
        place_of_supply (str):
        net_minor (int):
        tax_minor (int):
    """

    description: str
    treatment: str
    rate_bps: int
    tax_return: str
    place_of_supply: str
    net_minor: int
    tax_minor: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        description = self.description

        treatment = self.treatment

        rate_bps = self.rate_bps

        tax_return = self.tax_return

        place_of_supply = self.place_of_supply

        net_minor = self.net_minor

        tax_minor = self.tax_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "description": description,
                "treatment": treatment,
                "rate_bps": rate_bps,
                "tax_return": tax_return,
                "place_of_supply": place_of_supply,
                "net_minor": net_minor,
                "tax_minor": tax_minor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        description = d.pop("description")

        treatment = d.pop("treatment")

        rate_bps = d.pop("rate_bps")

        tax_return = d.pop("tax_return")

        place_of_supply = d.pop("place_of_supply")

        net_minor = d.pop("net_minor")

        tax_minor = d.pop("tax_minor")

        held_invoice_preview_lines_item = cls(
            description=description,
            treatment=treatment,
            rate_bps=rate_bps,
            tax_return=tax_return,
            place_of_supply=place_of_supply,
            net_minor=net_minor,
            tax_minor=tax_minor,
        )

        held_invoice_preview_lines_item.additional_properties = d
        return held_invoice_preview_lines_item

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
