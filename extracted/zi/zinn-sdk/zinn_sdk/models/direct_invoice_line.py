from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.direct_invoice_line_tax_service_type import DirectInvoiceLineTaxServiceType
from ..types import UNSET, Unset

T = TypeVar("T", bound="DirectInvoiceLine")


@_attrs_define
class DirectInvoiceLine:
    """
    Attributes:
        id (UUID):
        position (int):
        description (str): What the RECIPIENT reads, verbatim. The only thing they are given to recognise the charge by
            — they have no account, no order history and no support relationship to look it up in.
        quantity (int):
        unit_amount_minor (int): NET, per unit, in integer minor units of the invoice's currency.
        net_minor (int):
        taxable (bool): `false` means the supply is OUTSIDE THE SCOPE of VAT — a stated treatment on the document, with
            `tax_note` giving the reason. It does not mean the tax seam was skipped.
        tax_note (str | Unset):
        tax_service_type (DirectInvoiceLineTaxServiceType | Unset): The VAT classification the line is rated under;
            blank = an ordinary charge (`general_service`). `advertising_service` (a guest post or link placement, owner
            ruling 2026-11-27) is outside the scope of UK VAT for a consumer outside the UK, and its description is stored
            with the `advertising_service: ` prefix that renders as "Advertising service: " in the document's language.
    """

    id: UUID
    position: int
    description: str
    quantity: int
    unit_amount_minor: int
    net_minor: int
    taxable: bool
    tax_note: str | Unset = UNSET
    tax_service_type: DirectInvoiceLineTaxServiceType | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        position = self.position

        description = self.description

        quantity = self.quantity

        unit_amount_minor = self.unit_amount_minor

        net_minor = self.net_minor

        taxable = self.taxable

        tax_note = self.tax_note

        tax_service_type: str | Unset = UNSET
        if not isinstance(self.tax_service_type, Unset):
            tax_service_type = self.tax_service_type.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "position": position,
                "description": description,
                "quantity": quantity,
                "unit_amount_minor": unit_amount_minor,
                "net_minor": net_minor,
                "taxable": taxable,
            }
        )
        if tax_note is not UNSET:
            field_dict["tax_note"] = tax_note
        if tax_service_type is not UNSET:
            field_dict["tax_service_type"] = tax_service_type

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        position = d.pop("position")

        description = d.pop("description")

        quantity = d.pop("quantity")

        unit_amount_minor = d.pop("unit_amount_minor")

        net_minor = d.pop("net_minor")

        taxable = d.pop("taxable")

        tax_note = d.pop("tax_note", UNSET)

        _tax_service_type = d.pop("tax_service_type", UNSET)
        tax_service_type: DirectInvoiceLineTaxServiceType | Unset
        if isinstance(_tax_service_type, Unset):
            tax_service_type = UNSET
        else:
            tax_service_type = DirectInvoiceLineTaxServiceType(_tax_service_type)

        direct_invoice_line = cls(
            id=id,
            position=position,
            description=description,
            quantity=quantity,
            unit_amount_minor=unit_amount_minor,
            net_minor=net_minor,
            taxable=taxable,
            tax_note=tax_note,
            tax_service_type=tax_service_type,
        )

        direct_invoice_line.additional_properties = d
        return direct_invoice_line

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
