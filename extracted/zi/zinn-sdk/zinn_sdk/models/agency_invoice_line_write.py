from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..models.agency_invoice_line_write_kind import AgencyInvoiceLineWriteKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="AgencyInvoiceLineWrite")


@_attrs_define
class AgencyInvoiceLineWrite:
    """One line, as the builder sends it. Two shapes, chosen by `kind`. ⛔⛔ An **hourly** line carries the RATE and the
    minutes — never a per-minute unit price. £50.00/h ÷ 60 = 83.333p, and 83p × 90 min is £74.70 against a true £75.00:
    a silent, systematic under-bill on every hourly line, invisible to any test that only compares integers. The engine
    rounds once, from the rate.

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
            tax_rate_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            source_ref (str | Unset): Editing a draft only: send back the `source_ref` the line was read with, and an empty
                string on a line typed by hand. Logged work whose line is no longer on the draft then becomes billable again.
                When any line leaves this out, no work is given back until the draft is deleted or voided.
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
    source_ref: str | Unset = UNSET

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

        source_ref = self.source_ref

        field_dict: dict[str, Any] = {}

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

        source_ref = d.pop("source_ref", UNSET)

        agency_invoice_line_write = cls(
            description=description,
            kind=kind,
            minutes=minutes,
            rate_minor_per_hour=rate_minor_per_hour,
            quantity_micro=quantity_micro,
            unit_price_minor=unit_price_minor,
            unit_label=unit_label,
            discount_bps=discount_bps,
            tax_rate_id=tax_rate_id,
            source_ref=source_ref,
        )

        return agency_invoice_line_write
