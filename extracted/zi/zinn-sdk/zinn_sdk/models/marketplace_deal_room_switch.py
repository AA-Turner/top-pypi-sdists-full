from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceDealRoomSwitch")


@_attrs_define
class MarketplaceDealRoomSwitch:
    """s1014 L69 (docs/1068 §6) — the deal-room switch.

    Attributes:
        enabled (bool):
        changed_by (str):
        changed_at (datetime.datetime | None):
        policies (int): Listings whose seller asks for an NDA.
        signatures (int): NDAs signed.
        buyer_checks_from_minor (int | Unset): The KYC + proof-of-funds threshold, USD minor units (0 = every deal).
        data_room_pending (int | Unset): Data-room documents waiting for review.
        data_room_storage_ready (bool | Unset): Whether the private deal-room bucket is configured (uploads refuse when
            not).
        offers_open (int | Unset): Offers still open and not yet lapsed (docs/1068 §8).
        offers_accepted (int | Unset): Offers accepted (an agreed price; no money moved).
    """

    enabled: bool
    changed_by: str
    changed_at: datetime.datetime | None
    policies: int
    signatures: int
    buyer_checks_from_minor: int | Unset = UNSET
    data_room_pending: int | Unset = UNSET
    data_room_storage_ready: bool | Unset = UNSET
    offers_open: int | Unset = UNSET
    offers_accepted: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        changed_by = self.changed_by

        changed_at: None | str
        if isinstance(self.changed_at, datetime.datetime):
            changed_at = self.changed_at.isoformat()
        else:
            changed_at = self.changed_at

        policies = self.policies

        signatures = self.signatures

        buyer_checks_from_minor = self.buyer_checks_from_minor

        data_room_pending = self.data_room_pending

        data_room_storage_ready = self.data_room_storage_ready

        offers_open = self.offers_open

        offers_accepted = self.offers_accepted

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "enabled": enabled,
                "changed_by": changed_by,
                "changed_at": changed_at,
                "policies": policies,
                "signatures": signatures,
            }
        )
        if buyer_checks_from_minor is not UNSET:
            field_dict["buyer_checks_from_minor"] = buyer_checks_from_minor
        if data_room_pending is not UNSET:
            field_dict["data_room_pending"] = data_room_pending
        if data_room_storage_ready is not UNSET:
            field_dict["data_room_storage_ready"] = data_room_storage_ready
        if offers_open is not UNSET:
            field_dict["offers_open"] = offers_open
        if offers_accepted is not UNSET:
            field_dict["offers_accepted"] = offers_accepted

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled")

        changed_by = d.pop("changed_by")

        def _parse_changed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                changed_at_type_0 = datetime.datetime.fromisoformat(data)

                return changed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        changed_at = _parse_changed_at(d.pop("changed_at"))

        policies = d.pop("policies")

        signatures = d.pop("signatures")

        buyer_checks_from_minor = d.pop("buyer_checks_from_minor", UNSET)

        data_room_pending = d.pop("data_room_pending", UNSET)

        data_room_storage_ready = d.pop("data_room_storage_ready", UNSET)

        offers_open = d.pop("offers_open", UNSET)

        offers_accepted = d.pop("offers_accepted", UNSET)

        marketplace_deal_room_switch = cls(
            enabled=enabled,
            changed_by=changed_by,
            changed_at=changed_at,
            policies=policies,
            signatures=signatures,
            buyer_checks_from_minor=buyer_checks_from_minor,
            data_room_pending=data_room_pending,
            data_room_storage_ready=data_room_storage_ready,
            offers_open=offers_open,
            offers_accepted=offers_accepted,
        )

        marketplace_deal_room_switch.additional_properties = d
        return marketplace_deal_room_switch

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
