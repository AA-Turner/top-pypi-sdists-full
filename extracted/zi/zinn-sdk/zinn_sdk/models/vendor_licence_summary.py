from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="VendorLicenceSummary")


@_attrs_define
class VendorLicenceSummary:
    """The fleet-wide position from the last reconciliation pass.

    Attributes:
        last_reconciled_at (datetime.datetime | None): ⛔ `null` means reconciliation has **never completed**. That is
            the opposite of "we hold nothing", and a client must render it differently — every other count in this object is
            zero in both cases.
        held (int):
        matched (int):
        orphaned (int):
        stale (int):
        double_paid (int):
        unknown (int):
        missing (int): Workers holding no licence at this vendor. Informational, not a fault: most of the fleet
            legitimately runs on account-level key licences.
        workers_without_address (int): ⚠️ The honest uncertainty in `orphaned`. A worker whose address we never recorded
            cannot be matched to its licence, so this is the upper bound on how many orphan verdicts could be wrong.
        wasted_monthly_minor (int): Monthly spend on licences judged `orphaned` or `double_paid`, in minor units. ⚠️ `0`
            also means no price is known for those products — read it beside the counts.
        currency (str):
        enriched (bool): Whether the vendor's enrichment surface answered. ⛔ `false` ⇒ **no licence could be assessed
            for staleness**, so `stale: 0` means "not assessed", not "all fresh".
    """

    last_reconciled_at: datetime.datetime | None
    held: int
    matched: int
    orphaned: int
    stale: int
    double_paid: int
    unknown: int
    missing: int
    workers_without_address: int
    wasted_monthly_minor: int
    currency: str
    enriched: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        last_reconciled_at: None | str
        if isinstance(self.last_reconciled_at, datetime.datetime):
            last_reconciled_at = self.last_reconciled_at.isoformat()
        else:
            last_reconciled_at = self.last_reconciled_at

        held = self.held

        matched = self.matched

        orphaned = self.orphaned

        stale = self.stale

        double_paid = self.double_paid

        unknown = self.unknown

        missing = self.missing

        workers_without_address = self.workers_without_address

        wasted_monthly_minor = self.wasted_monthly_minor

        currency = self.currency

        enriched = self.enriched

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "last_reconciled_at": last_reconciled_at,
                "held": held,
                "matched": matched,
                "orphaned": orphaned,
                "stale": stale,
                "double_paid": double_paid,
                "unknown": unknown,
                "missing": missing,
                "workers_without_address": workers_without_address,
                "wasted_monthly_minor": wasted_monthly_minor,
                "currency": currency,
                "enriched": enriched,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_last_reconciled_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_reconciled_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_reconciled_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_reconciled_at = _parse_last_reconciled_at(d.pop("last_reconciled_at"))

        held = d.pop("held")

        matched = d.pop("matched")

        orphaned = d.pop("orphaned")

        stale = d.pop("stale")

        double_paid = d.pop("double_paid")

        unknown = d.pop("unknown")

        missing = d.pop("missing")

        workers_without_address = d.pop("workers_without_address")

        wasted_monthly_minor = d.pop("wasted_monthly_minor")

        currency = d.pop("currency")

        enriched = d.pop("enriched")

        vendor_licence_summary = cls(
            last_reconciled_at=last_reconciled_at,
            held=held,
            matched=matched,
            orphaned=orphaned,
            stale=stale,
            double_paid=double_paid,
            unknown=unknown,
            missing=missing,
            workers_without_address=workers_without_address,
            wasted_monthly_minor=wasted_monthly_minor,
            currency=currency,
            enriched=enriched,
        )

        vendor_licence_summary.additional_properties = d
        return vendor_licence_summary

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
