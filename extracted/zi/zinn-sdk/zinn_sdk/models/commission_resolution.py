from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.commission_resolution_source import CommissionResolutionSource

if TYPE_CHECKING:
    from ..models.commission_sample import CommissionSample


T = TypeVar("T", bound="CommissionResolution")


@_attrs_define
class CommissionResolution:
    """The commission in force for a vendor and listing type on a date, **and the row that produced it** (docs/78 §10.2,
    §10.3).

        Attributes:
            at (datetime.date):
            vendor_id (None | UUID):
            vendor_name (None | str):
            listing_type_id (None | UUID):
            listing_type_key (None | str):
            rate_bps (int):  Example: 1500.
            vendor_share_bps (int): What the vendor keeps — the "you keep 85%" figure (docs/78 §10.4). Example: 8500.
            source (CommissionResolutionSource): Which scope answered, or `first_party` when the seller is Zinn® itself —
                where there is no row by design, and which is deliberately distinguishable from a genuine 0 bps row.
            rate_id (None | UUID): The row that produced `rate_bps`. Null only for `first_party`. ⭐ Frozen onto every order
                alongside the rate, so a payout can always be explained.
            effective_from (datetime.date | None):
            effective_to (datetime.date | None):
            note (str):
            sample (CommissionSample): A worked $100.00 split, so an operator can check the rate by hand. ⛔ A sample, not a
                real order and not a price we charge.
    """

    at: datetime.date
    vendor_id: None | UUID
    vendor_name: None | str
    listing_type_id: None | UUID
    listing_type_key: None | str
    rate_bps: int
    vendor_share_bps: int
    source: CommissionResolutionSource
    rate_id: None | UUID
    effective_from: datetime.date | None
    effective_to: datetime.date | None
    note: str
    sample: CommissionSample
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        at = self.at.isoformat()

        vendor_id: None | str
        if isinstance(self.vendor_id, UUID):
            vendor_id = str(self.vendor_id)
        else:
            vendor_id = self.vendor_id

        vendor_name: None | str
        vendor_name = self.vendor_name

        listing_type_id: None | str
        if isinstance(self.listing_type_id, UUID):
            listing_type_id = str(self.listing_type_id)
        else:
            listing_type_id = self.listing_type_id

        listing_type_key: None | str
        listing_type_key = self.listing_type_key

        rate_bps = self.rate_bps

        vendor_share_bps = self.vendor_share_bps

        source = self.source.value

        rate_id: None | str
        if isinstance(self.rate_id, UUID):
            rate_id = str(self.rate_id)
        else:
            rate_id = self.rate_id

        effective_from: None | str
        if isinstance(self.effective_from, datetime.date):
            effective_from = self.effective_from.isoformat()
        else:
            effective_from = self.effective_from

        effective_to: None | str
        if isinstance(self.effective_to, datetime.date):
            effective_to = self.effective_to.isoformat()
        else:
            effective_to = self.effective_to

        note = self.note

        sample = self.sample.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "at": at,
                "vendor_id": vendor_id,
                "vendor_name": vendor_name,
                "listing_type_id": listing_type_id,
                "listing_type_key": listing_type_key,
                "rate_bps": rate_bps,
                "vendor_share_bps": vendor_share_bps,
                "source": source,
                "rate_id": rate_id,
                "effective_from": effective_from,
                "effective_to": effective_to,
                "note": note,
                "sample": sample,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.commission_sample import CommissionSample  # noqa: PLC0415

        d = dict(src_dict)
        at = datetime.date.fromisoformat(d.pop("at"))

        def _parse_vendor_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                vendor_id_type_0 = UUID(data)

                return vendor_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        vendor_id = _parse_vendor_id(d.pop("vendor_id"))

        def _parse_vendor_name(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        vendor_name = _parse_vendor_name(d.pop("vendor_name"))

        def _parse_listing_type_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                listing_type_id_type_0 = UUID(data)

                return listing_type_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        listing_type_id = _parse_listing_type_id(d.pop("listing_type_id"))

        def _parse_listing_type_key(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        listing_type_key = _parse_listing_type_key(d.pop("listing_type_key"))

        rate_bps = d.pop("rate_bps")

        vendor_share_bps = d.pop("vendor_share_bps")

        source = CommissionResolutionSource(d.pop("source"))

        def _parse_rate_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                rate_id_type_0 = UUID(data)

                return rate_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        rate_id = _parse_rate_id(d.pop("rate_id"))

        def _parse_effective_from(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                effective_from_type_0 = datetime.date.fromisoformat(data)

                return effective_from_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        effective_from = _parse_effective_from(d.pop("effective_from"))

        def _parse_effective_to(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                effective_to_type_0 = datetime.date.fromisoformat(data)

                return effective_to_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        effective_to = _parse_effective_to(d.pop("effective_to"))

        note = d.pop("note")

        sample = CommissionSample.from_dict(d.pop("sample"))

        commission_resolution = cls(
            at=at,
            vendor_id=vendor_id,
            vendor_name=vendor_name,
            listing_type_id=listing_type_id,
            listing_type_key=listing_type_key,
            rate_bps=rate_bps,
            vendor_share_bps=vendor_share_bps,
            source=source,
            rate_id=rate_id,
            effective_from=effective_from,
            effective_to=effective_to,
            note=note,
            sample=sample,
        )

        commission_resolution.additional_properties = d
        return commission_resolution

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
