from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.direct_invoice_create_lines_item_tax_service_type import DirectInvoiceCreateLinesItemTaxServiceType
from ..types import UNSET, Unset

T = TypeVar("T", bound="DirectInvoiceCreateLinesItem")


@_attrs_define
class DirectInvoiceCreateLinesItem:
    """
    Attributes:
        description (str):
        unit_amount_minor (int): NET, per unit, integer minor units. Zero is allowed and is the proof rail — a zero-
            total invoice settles through the whole path with no card presented.
        quantity (int | Unset):  Default: 1.
        taxable (bool | Unset):  Default: True.
        tax_note (str | Unset): Required when `taxable` is false. It prints on the document and reports on the return.
        tax_service_type (DirectInvoiceCreateLinesItemTaxServiceType | Unset): Blank = an ordinary charge.
            `advertising_service` for a guest post or link placement: rated by the advertising rule and described
            "Advertising service: …". Default: DirectInvoiceCreateLinesItemTaxServiceType.VALUE_0.
    """

    description: str
    unit_amount_minor: int
    quantity: int | Unset = 1
    taxable: bool | Unset = True
    tax_note: str | Unset = UNSET
    tax_service_type: DirectInvoiceCreateLinesItemTaxServiceType | Unset = (
        DirectInvoiceCreateLinesItemTaxServiceType.VALUE_0
    )
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        description = self.description

        unit_amount_minor = self.unit_amount_minor

        quantity = self.quantity

        taxable = self.taxable

        tax_note = self.tax_note

        tax_service_type: str | Unset = UNSET
        if not isinstance(self.tax_service_type, Unset):
            tax_service_type = self.tax_service_type.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "description": description,
                "unit_amount_minor": unit_amount_minor,
            }
        )
        if quantity is not UNSET:
            field_dict["quantity"] = quantity
        if taxable is not UNSET:
            field_dict["taxable"] = taxable
        if tax_note is not UNSET:
            field_dict["tax_note"] = tax_note
        if tax_service_type is not UNSET:
            field_dict["tax_service_type"] = tax_service_type

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        description = d.pop("description")

        unit_amount_minor = d.pop("unit_amount_minor")

        quantity = d.pop("quantity", UNSET)

        taxable = d.pop("taxable", UNSET)

        tax_note = d.pop("tax_note", UNSET)

        _tax_service_type = d.pop("tax_service_type", UNSET)
        tax_service_type: DirectInvoiceCreateLinesItemTaxServiceType | Unset
        if isinstance(_tax_service_type, Unset):
            tax_service_type = UNSET
        else:
            tax_service_type = DirectInvoiceCreateLinesItemTaxServiceType(_tax_service_type)

        direct_invoice_create_lines_item = cls(
            description=description,
            unit_amount_minor=unit_amount_minor,
            quantity=quantity,
            taxable=taxable,
            tax_note=tax_note,
            tax_service_type=tax_service_type,
        )

        direct_invoice_create_lines_item.additional_properties = d
        return direct_invoice_create_lines_item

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
