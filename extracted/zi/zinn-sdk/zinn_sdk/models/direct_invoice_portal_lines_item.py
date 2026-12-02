from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="DirectInvoicePortalLinesItem")


@_attrs_define
class DirectInvoicePortalLinesItem:
    """
    Attributes:
        description (str):
        quantity (str):
        unit_price (str):
        total (str):
        tax_note (str | Unset): The tax sentence for this line, in the reader's language. A staff member's own outside-
            scope reason is rendered verbatim and untranslated — machine-translating a tax position is not something there
            is a safe version of.
    """

    description: str
    quantity: str
    unit_price: str
    total: str
    tax_note: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        description = self.description

        quantity = self.quantity

        unit_price = self.unit_price

        total = self.total

        tax_note = self.tax_note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "description": description,
                "quantity": quantity,
                "unit_price": unit_price,
                "total": total,
            }
        )
        if tax_note is not UNSET:
            field_dict["tax_note"] = tax_note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        description = d.pop("description")

        quantity = d.pop("quantity")

        unit_price = d.pop("unit_price")

        total = d.pop("total")

        tax_note = d.pop("tax_note", UNSET)

        direct_invoice_portal_lines_item = cls(
            description=description,
            quantity=quantity,
            unit_price=unit_price,
            total=total,
            tax_note=tax_note,
        )

        direct_invoice_portal_lines_item.additional_properties = d
        return direct_invoice_portal_lines_item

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
