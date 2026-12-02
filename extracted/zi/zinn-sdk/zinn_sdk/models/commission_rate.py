from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.commission_scope import CommissionScope

T = TypeVar("T", bound="CommissionRate")


@_attrs_define
class CommissionRate:
    """One dated commission row (docs/78 §10.1). A change is effective-dated, never retroactive: end the current row and
    add one starting the next day.

        Attributes:
            id (UUID):
            scope (CommissionScope): The four scopes of docs/78 §10.1, from broadest to narrowest. Resolution takes the most
                specific row in force on the day.
            listing_type_id (None | UUID):
            listing_type_key (None | str):
            vendor_id (None | UUID):
            vendor_name (None | str):
            rate_bps (int): Basis points. **1500 = 15%.** ⛔ Never a float — the same rule as money (§2.8). A value between 1
                and 99 is refused as a percentage typed into a basis-points field. Example: 1500.
            effective_from (datetime.date):
            effective_to (datetime.date | None): Last day it applies, or `null` while still in force.
            in_force (bool): Computed against today, so the console never re-implements the date comparison and disagrees
                with the engine about which rate is live.
            changed_by (str): Who wrote the row. This moves money, so the actor is part of the row.
            changed_at (datetime.datetime):
            note (str):
    """

    id: UUID
    scope: CommissionScope
    listing_type_id: None | UUID
    listing_type_key: None | str
    vendor_id: None | UUID
    vendor_name: None | str
    rate_bps: int
    effective_from: datetime.date
    effective_to: datetime.date | None
    in_force: bool
    changed_by: str
    changed_at: datetime.datetime
    note: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        scope = self.scope.value

        listing_type_id: None | str
        if isinstance(self.listing_type_id, UUID):
            listing_type_id = str(self.listing_type_id)
        else:
            listing_type_id = self.listing_type_id

        listing_type_key: None | str
        listing_type_key = self.listing_type_key

        vendor_id: None | str
        if isinstance(self.vendor_id, UUID):
            vendor_id = str(self.vendor_id)
        else:
            vendor_id = self.vendor_id

        vendor_name: None | str
        vendor_name = self.vendor_name

        rate_bps = self.rate_bps

        effective_from = self.effective_from.isoformat()

        effective_to: None | str
        if isinstance(self.effective_to, datetime.date):
            effective_to = self.effective_to.isoformat()
        else:
            effective_to = self.effective_to

        in_force = self.in_force

        changed_by = self.changed_by

        changed_at = self.changed_at.isoformat()

        note = self.note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "scope": scope,
                "listing_type_id": listing_type_id,
                "listing_type_key": listing_type_key,
                "vendor_id": vendor_id,
                "vendor_name": vendor_name,
                "rate_bps": rate_bps,
                "effective_from": effective_from,
                "effective_to": effective_to,
                "in_force": in_force,
                "changed_by": changed_by,
                "changed_at": changed_at,
                "note": note,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        scope = CommissionScope(d.pop("scope"))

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

        rate_bps = d.pop("rate_bps")

        effective_from = datetime.date.fromisoformat(d.pop("effective_from"))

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

        in_force = d.pop("in_force")

        changed_by = d.pop("changed_by")

        changed_at = datetime.datetime.fromisoformat(d.pop("changed_at"))

        note = d.pop("note")

        commission_rate = cls(
            id=id,
            scope=scope,
            listing_type_id=listing_type_id,
            listing_type_key=listing_type_key,
            vendor_id=vendor_id,
            vendor_name=vendor_name,
            rate_bps=rate_bps,
            effective_from=effective_from,
            effective_to=effective_to,
            in_force=in_force,
            changed_by=changed_by,
            changed_at=changed_at,
            note=note,
        )

        commission_rate.additional_properties = d
        return commission_rate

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
