from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.agency_invoice_line_write_kind import AgencyInvoiceLineWriteKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="AgencyInvoiceLine")


@_attrs_define
class AgencyInvoiceLine:
    """
    Attributes:
        description (str | Unset):
        kind (AgencyInvoiceLineWriteKind | Unset):  Default: AgencyInvoiceLineWriteKind.QUANTITY.
        minutes (int | Unset): `kind: hourly` — the duration billed.
        rate_minor_per_hour (int | Unset): `kind: hourly` — the hourly rate in minor units.
        quantity_micro (int | Unset): "`kind: quantity` — MILLIONTHS of a unit. One item is `1000000`. Micro rather than
            milli because milli cannot represent a third: 0.333 h × £50.00 is £16.65 against a true £16.67."
        unit_price_minor (int | Unset):
        unit_label (str | Unset): "hour", "item", "word" — presentational only.
        discount_bps (int | Unset):
        tax_rate_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        position (int | Unset):
        quantity_display (str | Unset): The quantity as the document prints it, at the precision that makes the row
            multiply out — 7 minutes at £60.00/h reads `0.116667`, and 0.116667 × 60 is £7.00 to the penny.
        tax_rate_bps (int | Unset): The rate as it was when this line was saved. ⭐ Copied, not looked up, so changing
            "VAT" from 20% to 17.5% next April cannot restate last month's invoice.
        tax_rate_name (str | Unset):
        line_total_minor (int | Unset):
        source_ref (str | Unset): Where the line came from — a time-entry id when the invoice was generated from tracked
            time. Empty for a line typed by hand.
    """

    description: str | Unset = UNSET
    kind: AgencyInvoiceLineWriteKind | Unset = AgencyInvoiceLineWriteKind.QUANTITY
    minutes: int | Unset = UNSET
    rate_minor_per_hour: int | Unset = UNSET
    quantity_micro: int | Unset = UNSET
    unit_price_minor: int | Unset = UNSET
    unit_label: str | Unset = UNSET
    discount_bps: int | Unset = UNSET
    tax_rate_id: UUID | Unset = UNSET
    id: UUID | Unset = UNSET
    position: int | Unset = UNSET
    quantity_display: str | Unset = UNSET
    tax_rate_bps: int | Unset = UNSET
    tax_rate_name: str | Unset = UNSET
    line_total_minor: int | Unset = UNSET
    source_ref: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        description = self.description

        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        minutes = self.minutes

        rate_minor_per_hour = self.rate_minor_per_hour

        quantity_micro = self.quantity_micro

        unit_price_minor = self.unit_price_minor

        unit_label = self.unit_label

        discount_bps = self.discount_bps

        tax_rate_id: str | Unset = UNSET
        if not isinstance(self.tax_rate_id, Unset):
            tax_rate_id = str(self.tax_rate_id)

        id: str | Unset = UNSET
        if not isinstance(self.id, Unset):
            id = str(self.id)

        position = self.position

        quantity_display = self.quantity_display

        tax_rate_bps = self.tax_rate_bps

        tax_rate_name = self.tax_rate_name

        line_total_minor = self.line_total_minor

        source_ref = self.source_ref

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if description is not UNSET:
            field_dict["description"] = description
        if kind is not UNSET:
            field_dict["kind"] = kind
        if minutes is not UNSET:
            field_dict["minutes"] = minutes
        if rate_minor_per_hour is not UNSET:
            field_dict["rate_minor_per_hour"] = rate_minor_per_hour
        if quantity_micro is not UNSET:
            field_dict["quantity_micro"] = quantity_micro
        if unit_price_minor is not UNSET:
            field_dict["unit_price_minor"] = unit_price_minor
        if unit_label is not UNSET:
            field_dict["unit_label"] = unit_label
        if discount_bps is not UNSET:
            field_dict["discount_bps"] = discount_bps
        if tax_rate_id is not UNSET:
            field_dict["tax_rate_id"] = tax_rate_id
        if id is not UNSET:
            field_dict["id"] = id
        if position is not UNSET:
            field_dict["position"] = position
        if quantity_display is not UNSET:
            field_dict["quantity_display"] = quantity_display
        if tax_rate_bps is not UNSET:
            field_dict["tax_rate_bps"] = tax_rate_bps
        if tax_rate_name is not UNSET:
            field_dict["tax_rate_name"] = tax_rate_name
        if line_total_minor is not UNSET:
            field_dict["line_total_minor"] = line_total_minor
        if source_ref is not UNSET:
            field_dict["source_ref"] = source_ref

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        description = d.pop("description", UNSET)

        _kind = d.pop("kind", UNSET)
        kind: AgencyInvoiceLineWriteKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = AgencyInvoiceLineWriteKind(_kind)

        minutes = d.pop("minutes", UNSET)

        rate_minor_per_hour = d.pop("rate_minor_per_hour", UNSET)

        quantity_micro = d.pop("quantity_micro", UNSET)

        unit_price_minor = d.pop("unit_price_minor", UNSET)

        unit_label = d.pop("unit_label", UNSET)

        discount_bps = d.pop("discount_bps", UNSET)

        _tax_rate_id = d.pop("tax_rate_id", UNSET)
        tax_rate_id: UUID | Unset
        if isinstance(_tax_rate_id, Unset):
            tax_rate_id = UNSET
        else:
            tax_rate_id = UUID(_tax_rate_id)

        _id = d.pop("id", UNSET)
        id: UUID | Unset
        if isinstance(_id, Unset):
            id = UNSET
        else:
            id = UUID(_id)

        position = d.pop("position", UNSET)

        quantity_display = d.pop("quantity_display", UNSET)

        tax_rate_bps = d.pop("tax_rate_bps", UNSET)

        tax_rate_name = d.pop("tax_rate_name", UNSET)

        line_total_minor = d.pop("line_total_minor", UNSET)

        source_ref = d.pop("source_ref", UNSET)

        agency_invoice_line = cls(
            description=description,
            kind=kind,
            minutes=minutes,
            rate_minor_per_hour=rate_minor_per_hour,
            quantity_micro=quantity_micro,
            unit_price_minor=unit_price_minor,
            unit_label=unit_label,
            discount_bps=discount_bps,
            tax_rate_id=tax_rate_id,
            id=id,
            position=position,
            quantity_display=quantity_display,
            tax_rate_bps=tax_rate_bps,
            tax_rate_name=tax_rate_name,
            line_total_minor=line_total_minor,
            source_ref=source_ref,
        )

        agency_invoice_line.additional_properties = d
        return agency_invoice_line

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
