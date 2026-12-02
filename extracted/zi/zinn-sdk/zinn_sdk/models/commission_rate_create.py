from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.commission_scope import CommissionScope
from ..types import UNSET, Unset

T = TypeVar("T", bound="CommissionRateCreate")


@_attrs_define
class CommissionRateCreate:
    """
    Attributes:
        scope (CommissionScope): The four scopes of docs/78 §10.1, from broadest to narrowest. Resolution takes the most
            specific row in force on the day.
        rate_bps (int):  Example: 1500.
        effective_from (datetime.date):
        listing_type_id (None | Unset | UUID): Required for `listing_type` and `vendor_listing_type`; refused otherwise.
        vendor_id (None | Unset | UUID): Required for `vendor` and `vendor_listing_type`; refused otherwise.
        effective_to (datetime.date | None | Unset):
        note (str | Unset):
    """

    scope: CommissionScope
    rate_bps: int
    effective_from: datetime.date
    listing_type_id: None | Unset | UUID = UNSET
    vendor_id: None | Unset | UUID = UNSET
    effective_to: datetime.date | None | Unset = UNSET
    note: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        scope = self.scope.value

        rate_bps = self.rate_bps

        effective_from = self.effective_from.isoformat()

        listing_type_id: None | str | Unset
        if isinstance(self.listing_type_id, Unset):
            listing_type_id = UNSET
        elif isinstance(self.listing_type_id, UUID):
            listing_type_id = str(self.listing_type_id)
        else:
            listing_type_id = self.listing_type_id

        vendor_id: None | str | Unset
        if isinstance(self.vendor_id, Unset):
            vendor_id = UNSET
        elif isinstance(self.vendor_id, UUID):
            vendor_id = str(self.vendor_id)
        else:
            vendor_id = self.vendor_id

        effective_to: None | str | Unset
        if isinstance(self.effective_to, Unset):
            effective_to = UNSET
        elif isinstance(self.effective_to, datetime.date):
            effective_to = self.effective_to.isoformat()
        else:
            effective_to = self.effective_to

        note = self.note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "scope": scope,
                "rate_bps": rate_bps,
                "effective_from": effective_from,
            }
        )
        if listing_type_id is not UNSET:
            field_dict["listing_type_id"] = listing_type_id
        if vendor_id is not UNSET:
            field_dict["vendor_id"] = vendor_id
        if effective_to is not UNSET:
            field_dict["effective_to"] = effective_to
        if note is not UNSET:
            field_dict["note"] = note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        scope = CommissionScope(d.pop("scope"))

        rate_bps = d.pop("rate_bps")

        effective_from = datetime.date.fromisoformat(d.pop("effective_from"))

        def _parse_listing_type_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                listing_type_id_type_0 = UUID(data)

                return listing_type_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        listing_type_id = _parse_listing_type_id(d.pop("listing_type_id", UNSET))

        def _parse_vendor_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                vendor_id_type_0 = UUID(data)

                return vendor_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        vendor_id = _parse_vendor_id(d.pop("vendor_id", UNSET))

        def _parse_effective_to(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                effective_to_type_0 = datetime.date.fromisoformat(data)

                return effective_to_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        effective_to = _parse_effective_to(d.pop("effective_to", UNSET))

        note = d.pop("note", UNSET)

        commission_rate_create = cls(
            scope=scope,
            rate_bps=rate_bps,
            effective_from=effective_from,
            listing_type_id=listing_type_id,
            vendor_id=vendor_id,
            effective_to=effective_to,
            note=note,
        )

        commission_rate_create.additional_properties = d
        return commission_rate_create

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
