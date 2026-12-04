from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.tax_treatment import TaxTreatment
from ..types import UNSET, Unset

T = TypeVar("T", bound="InvoiceLine")


@_attrs_define
class InvoiceLine:
    """One line of a legal invoice or credit note — **write-once and frozen at issue**, so it is the amount and rate that
    were actually billed, never a live recomputation. Distinct from `OrderLine`: an order line records what was bought
    (its kind, what it provisioned, its metadata); an invoice line records what was charged and at what tax rate.

        Attributes:
            id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
            description (str): The line as issued. On a line for a plan the leading plan name is served in the caller's
                stored interface language (DAY-0860); the issued document and its PDF keep the text as issued.
            quantity (int):
            unit_amount_minor (int):
            discount_minor (int):
            currency (str): ISO 4217 currency code (money is minor units + this code). Example: USD.
            tax_rate_bps (int): The captured rate in basis points (20% = 2000), frozen at issue.
            tax_amount_minor (int):
            tax_treatment (TaxTreatment): How a line was taxed, captured at issue and never recomputed. `not_registered`
                means no registration of the seller covered the supply date. An order placed through a partner's checkout
                (PBN.LTD's V1) is Zinn Digital®'s sale and is rated by the same rules (s1014 TAX2, owner 2026-10-22).
            tax_service_type (str | Unset): `electronically_supplied` or `general_service`, frozen at issue — the
                classification that decided **where** this line was supplied. Blank on documents issued before it existed; those
                were all `not_registered` at 0%, so nobody classified them and inventing one now would put historical money on a
                return nobody chose.
            tax_return (str | Unset): Which VAT return this line's tax lands on — `uk_vat`, `non_union_oss` or `none`.
                **Stored, not derived**: the quarterly OSS figures are then a `GROUP BY` over what was actually charged, rather
                than a re-derivation of last quarter's sales against today's rules.
            place_of_supply (str | Unset): The member state of consumption — the country whose rate was applied. Usually the
                buyer's, but `GB` for a service we perform ourselves, which is supplied where the *supplier* belongs.
            product_line (str | Unset): The product line this line billed for; empty when it names none.
    """

    id: UUID
    description: str
    quantity: int
    unit_amount_minor: int
    discount_minor: int
    currency: str
    tax_rate_bps: int
    tax_amount_minor: int
    tax_treatment: TaxTreatment
    tax_service_type: str | Unset = UNSET
    tax_return: str | Unset = UNSET
    place_of_supply: str | Unset = UNSET
    product_line: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        description = self.description

        quantity = self.quantity

        unit_amount_minor = self.unit_amount_minor

        discount_minor = self.discount_minor

        currency = self.currency

        tax_rate_bps = self.tax_rate_bps

        tax_amount_minor = self.tax_amount_minor

        tax_treatment = self.tax_treatment.value

        tax_service_type = self.tax_service_type

        tax_return = self.tax_return

        place_of_supply = self.place_of_supply

        product_line = self.product_line

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "description": description,
                "quantity": quantity,
                "unit_amount_minor": unit_amount_minor,
                "discount_minor": discount_minor,
                "currency": currency,
                "tax_rate_bps": tax_rate_bps,
                "tax_amount_minor": tax_amount_minor,
                "tax_treatment": tax_treatment,
            }
        )
        if tax_service_type is not UNSET:
            field_dict["tax_service_type"] = tax_service_type
        if tax_return is not UNSET:
            field_dict["tax_return"] = tax_return
        if place_of_supply is not UNSET:
            field_dict["place_of_supply"] = place_of_supply
        if product_line is not UNSET:
            field_dict["product_line"] = product_line

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        description = d.pop("description")

        quantity = d.pop("quantity")

        unit_amount_minor = d.pop("unit_amount_minor")

        discount_minor = d.pop("discount_minor")

        currency = d.pop("currency")

        tax_rate_bps = d.pop("tax_rate_bps")

        tax_amount_minor = d.pop("tax_amount_minor")

        tax_treatment = TaxTreatment(d.pop("tax_treatment"))

        tax_service_type = d.pop("tax_service_type", UNSET)

        tax_return = d.pop("tax_return", UNSET)

        place_of_supply = d.pop("place_of_supply", UNSET)

        product_line = d.pop("product_line", UNSET)

        invoice_line = cls(
            id=id,
            description=description,
            quantity=quantity,
            unit_amount_minor=unit_amount_minor,
            discount_minor=discount_minor,
            currency=currency,
            tax_rate_bps=tax_rate_bps,
            tax_amount_minor=tax_amount_minor,
            tax_treatment=tax_treatment,
            tax_service_type=tax_service_type,
            tax_return=tax_return,
            place_of_supply=place_of_supply,
            product_line=product_line,
        )

        invoice_line.additional_properties = d
        return invoice_line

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
