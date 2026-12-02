from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminAdsWatchedNetwork")


@_attrs_define
class AdminAdsWatchedNetwork:
    """One ad network on the Zinn® Ads watch list (za-203).

    Attributes:
        key (str): The value its platform choice would take once built.
        name (str):
        api_verified (bool): The vendor publishes an ads API a third party can call.
        evidence_url (str): The public API reference that was fetched.
        api_name (str):
        access (str): What a third-party tool needs before it can call the API.
        checked_on (datetime.date):
    """

    key: str
    name: str
    api_verified: bool
    evidence_url: str
    api_name: str
    access: str
    checked_on: datetime.date
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        name = self.name

        api_verified = self.api_verified

        evidence_url = self.evidence_url

        api_name = self.api_name

        access = self.access

        checked_on = self.checked_on.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "name": name,
                "api_verified": api_verified,
                "evidence_url": evidence_url,
                "api_name": api_name,
                "access": access,
                "checked_on": checked_on,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        name = d.pop("name")

        api_verified = d.pop("api_verified")

        evidence_url = d.pop("evidence_url")

        api_name = d.pop("api_name")

        access = d.pop("access")

        checked_on = datetime.date.fromisoformat(d.pop("checked_on"))

        admin_ads_watched_network = cls(
            key=key,
            name=name,
            api_verified=api_verified,
            evidence_url=evidence_url,
            api_name=api_name,
            access=access,
            checked_on=checked_on,
        )

        admin_ads_watched_network.additional_properties = d
        return admin_ads_watched_network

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
