from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_cdn_suspension_automove_status import AdminCdnSuspensionAutomoveStatus
from ..models.admin_cdn_suspension_state import AdminCdnSuspensionState
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminCdnSuspension")


@_attrs_define
class AdminCdnSuspension:
    """One CDN provider-suspension episode and its automatic move (s1014 L04).

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        domain (str):  Example: example.com.
        vendor (str):  Example: bunnycdn.
        state (AdminCdnSuspensionState):
        zone_id (str):
        first_seen (datetime.datetime):
        last_seen (datetime.datetime):
        automove_status (AdminCdnSuspensionAutomoveStatus):
        signal (str | Unset):  Example: Suspended=true.
        cleared_at (datetime.datetime | None | Unset):
        clear_reason (str | Unset):
        automove_reason (str | Unset): Machine key: own_account · not_on_pool · no_target · not_in_good_standing ·
            move_refused · move_failed · dns_not_with_us · not_serving_after_move · site_not_live · awaiting_nameservers ·
            awaiting_record (a pull-CDN move whose DNS is elsewhere waits for the customer to change the one record) ·
            domain_not_registered (the refusal says no registry knows the domain: never moved, the customer registers it).
        automove_detail (str | Unset):
        target_vendor (str | Unset):  Example: keycdn.
        swap_id (None | Unset | UUID):
        moved_at (datetime.datetime | None | Unset):
        customer_told_at (datetime.datetime | None | Unset):
        customer_back_at (datetime.datetime | None | Unset):
    """

    id: UUID
    org_id: UUID
    site_id: UUID
    domain: str
    vendor: str
    state: AdminCdnSuspensionState
    zone_id: str
    first_seen: datetime.datetime
    last_seen: datetime.datetime
    automove_status: AdminCdnSuspensionAutomoveStatus
    signal: str | Unset = UNSET
    cleared_at: datetime.datetime | None | Unset = UNSET
    clear_reason: str | Unset = UNSET
    automove_reason: str | Unset = UNSET
    automove_detail: str | Unset = UNSET
    target_vendor: str | Unset = UNSET
    swap_id: None | Unset | UUID = UNSET
    moved_at: datetime.datetime | None | Unset = UNSET
    customer_told_at: datetime.datetime | None | Unset = UNSET
    customer_back_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        site_id = str(self.site_id)

        domain = self.domain

        vendor = self.vendor

        state = self.state.value

        zone_id = self.zone_id

        first_seen = self.first_seen.isoformat()

        last_seen = self.last_seen.isoformat()

        automove_status = self.automove_status.value

        signal = self.signal

        cleared_at: None | str | Unset
        if isinstance(self.cleared_at, Unset):
            cleared_at = UNSET
        elif isinstance(self.cleared_at, datetime.datetime):
            cleared_at = self.cleared_at.isoformat()
        else:
            cleared_at = self.cleared_at

        clear_reason = self.clear_reason

        automove_reason = self.automove_reason

        automove_detail = self.automove_detail

        target_vendor = self.target_vendor

        swap_id: None | str | Unset
        if isinstance(self.swap_id, Unset):
            swap_id = UNSET
        elif isinstance(self.swap_id, UUID):
            swap_id = str(self.swap_id)
        else:
            swap_id = self.swap_id

        moved_at: None | str | Unset
        if isinstance(self.moved_at, Unset):
            moved_at = UNSET
        elif isinstance(self.moved_at, datetime.datetime):
            moved_at = self.moved_at.isoformat()
        else:
            moved_at = self.moved_at

        customer_told_at: None | str | Unset
        if isinstance(self.customer_told_at, Unset):
            customer_told_at = UNSET
        elif isinstance(self.customer_told_at, datetime.datetime):
            customer_told_at = self.customer_told_at.isoformat()
        else:
            customer_told_at = self.customer_told_at

        customer_back_at: None | str | Unset
        if isinstance(self.customer_back_at, Unset):
            customer_back_at = UNSET
        elif isinstance(self.customer_back_at, datetime.datetime):
            customer_back_at = self.customer_back_at.isoformat()
        else:
            customer_back_at = self.customer_back_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "site_id": site_id,
                "domain": domain,
                "vendor": vendor,
                "state": state,
                "zone_id": zone_id,
                "first_seen": first_seen,
                "last_seen": last_seen,
                "automove_status": automove_status,
            }
        )
        if signal is not UNSET:
            field_dict["signal"] = signal
        if cleared_at is not UNSET:
            field_dict["cleared_at"] = cleared_at
        if clear_reason is not UNSET:
            field_dict["clear_reason"] = clear_reason
        if automove_reason is not UNSET:
            field_dict["automove_reason"] = automove_reason
        if automove_detail is not UNSET:
            field_dict["automove_detail"] = automove_detail
        if target_vendor is not UNSET:
            field_dict["target_vendor"] = target_vendor
        if swap_id is not UNSET:
            field_dict["swap_id"] = swap_id
        if moved_at is not UNSET:
            field_dict["moved_at"] = moved_at
        if customer_told_at is not UNSET:
            field_dict["customer_told_at"] = customer_told_at
        if customer_back_at is not UNSET:
            field_dict["customer_back_at"] = customer_back_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        site_id = UUID(d.pop("site_id"))

        domain = d.pop("domain")

        vendor = d.pop("vendor")

        state = AdminCdnSuspensionState(d.pop("state"))

        zone_id = d.pop("zone_id")

        first_seen = datetime.datetime.fromisoformat(d.pop("first_seen"))

        last_seen = datetime.datetime.fromisoformat(d.pop("last_seen"))

        automove_status = AdminCdnSuspensionAutomoveStatus(d.pop("automove_status"))

        signal = d.pop("signal", UNSET)

        def _parse_cleared_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                cleared_at_type_0 = datetime.datetime.fromisoformat(data)

                return cleared_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        cleared_at = _parse_cleared_at(d.pop("cleared_at", UNSET))

        clear_reason = d.pop("clear_reason", UNSET)

        automove_reason = d.pop("automove_reason", UNSET)

        automove_detail = d.pop("automove_detail", UNSET)

        target_vendor = d.pop("target_vendor", UNSET)

        def _parse_swap_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                swap_id_type_0 = UUID(data)

                return swap_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        swap_id = _parse_swap_id(d.pop("swap_id", UNSET))

        def _parse_moved_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                moved_at_type_0 = datetime.datetime.fromisoformat(data)

                return moved_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        moved_at = _parse_moved_at(d.pop("moved_at", UNSET))

        def _parse_customer_told_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                customer_told_at_type_0 = datetime.datetime.fromisoformat(data)

                return customer_told_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        customer_told_at = _parse_customer_told_at(d.pop("customer_told_at", UNSET))

        def _parse_customer_back_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                customer_back_at_type_0 = datetime.datetime.fromisoformat(data)

                return customer_back_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        customer_back_at = _parse_customer_back_at(d.pop("customer_back_at", UNSET))

        admin_cdn_suspension = cls(
            id=id,
            org_id=org_id,
            site_id=site_id,
            domain=domain,
            vendor=vendor,
            state=state,
            zone_id=zone_id,
            first_seen=first_seen,
            last_seen=last_seen,
            automove_status=automove_status,
            signal=signal,
            cleared_at=cleared_at,
            clear_reason=clear_reason,
            automove_reason=automove_reason,
            automove_detail=automove_detail,
            target_vendor=target_vendor,
            swap_id=swap_id,
            moved_at=moved_at,
            customer_told_at=customer_told_at,
            customer_back_at=customer_back_at,
        )

        admin_cdn_suspension.additional_properties = d
        return admin_cdn_suspension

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
