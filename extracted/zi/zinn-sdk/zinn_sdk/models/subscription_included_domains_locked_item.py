from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.subscription_included_domains_locked_item_release import SubscriptionIncludedDomainsLockedItemRelease


T = TypeVar("T", bound="SubscriptionIncludedDomainsLockedItem")


@_attrs_define
class SubscriptionIncludedDomainsLockedItem:
    """
    Attributes:
        fqdn (str):
        locked_until (datetime.datetime):
        release (SubscriptionIncludedDomainsLockedItemRelease):
    """

    fqdn: str
    locked_until: datetime.datetime
    release: SubscriptionIncludedDomainsLockedItemRelease
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        fqdn = self.fqdn

        locked_until = self.locked_until.isoformat()

        release = self.release.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "fqdn": fqdn,
                "locked_until": locked_until,
                "release": release,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.subscription_included_domains_locked_item_release import (
            SubscriptionIncludedDomainsLockedItemRelease,  # noqa: PLC0415
        )

        d = dict(src_dict)
        fqdn = d.pop("fqdn")

        locked_until = datetime.datetime.fromisoformat(d.pop("locked_until"))

        release = SubscriptionIncludedDomainsLockedItemRelease.from_dict(d.pop("release"))

        subscription_included_domains_locked_item = cls(
            fqdn=fqdn,
            locked_until=locked_until,
            release=release,
        )

        subscription_included_domains_locked_item.additional_properties = d
        return subscription_included_domains_locked_item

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
