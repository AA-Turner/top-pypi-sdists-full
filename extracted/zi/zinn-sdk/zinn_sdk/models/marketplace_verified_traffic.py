from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceVerifiedTraffic")


@_attrs_define
class MarketplaceVerifiedTraffic:
    """Q287 — "GA4 verified traffic": read from the seller's own GA4 property, which measures this listing's host. Empty
    (`{}`) when the listing has none, or when Google stopped accepting the seller's grant (a number we cannot re-check
    is not shown as verified).

        Attributes:
            provider (str | Unset):  Example: ga4.
            sessions_30d (int | Unset):
            users_30d (int | Unset):
            sessions_90d (int | Unset):
            users_90d (int | Unset):
            measured_at (datetime.datetime | Unset):
            host (str | Unset): The host the property was matched on.
    """

    provider: str | Unset = UNSET
    sessions_30d: int | Unset = UNSET
    users_30d: int | Unset = UNSET
    sessions_90d: int | Unset = UNSET
    users_90d: int | Unset = UNSET
    measured_at: datetime.datetime | Unset = UNSET
    host: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        provider = self.provider

        sessions_30d = self.sessions_30d

        users_30d = self.users_30d

        sessions_90d = self.sessions_90d

        users_90d = self.users_90d

        measured_at: str | Unset = UNSET
        if not isinstance(self.measured_at, Unset):
            measured_at = self.measured_at.isoformat()

        host = self.host

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if provider is not UNSET:
            field_dict["provider"] = provider
        if sessions_30d is not UNSET:
            field_dict["sessions_30d"] = sessions_30d
        if users_30d is not UNSET:
            field_dict["users_30d"] = users_30d
        if sessions_90d is not UNSET:
            field_dict["sessions_90d"] = sessions_90d
        if users_90d is not UNSET:
            field_dict["users_90d"] = users_90d
        if measured_at is not UNSET:
            field_dict["measured_at"] = measured_at
        if host is not UNSET:
            field_dict["host"] = host

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        provider = d.pop("provider", UNSET)

        sessions_30d = d.pop("sessions_30d", UNSET)

        users_30d = d.pop("users_30d", UNSET)

        sessions_90d = d.pop("sessions_90d", UNSET)

        users_90d = d.pop("users_90d", UNSET)

        _measured_at = d.pop("measured_at", UNSET)
        measured_at: datetime.datetime | Unset
        if isinstance(_measured_at, Unset):
            measured_at = UNSET
        else:
            measured_at = datetime.datetime.fromisoformat(_measured_at)

        host = d.pop("host", UNSET)

        marketplace_verified_traffic = cls(
            provider=provider,
            sessions_30d=sessions_30d,
            users_30d=users_30d,
            sessions_90d=sessions_90d,
            users_90d=users_90d,
            measured_at=measured_at,
            host=host,
        )

        marketplace_verified_traffic.additional_properties = d
        return marketplace_verified_traffic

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
