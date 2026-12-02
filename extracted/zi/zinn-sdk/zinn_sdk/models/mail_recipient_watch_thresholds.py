from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="MailRecipientWatchThresholds")


@_attrs_define
class MailRecipientWatchThresholds:
    """
    Attributes:
        site_24h (int):
        all_sites_24h (int):
    """

    site_24h: int
    all_sites_24h: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_24h = self.site_24h

        all_sites_24h = self.all_sites_24h

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_24h": site_24h,
                "all_sites_24h": all_sites_24h,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_24h = d.pop("site_24h")

        all_sites_24h = d.pop("all_sites_24h")

        mail_recipient_watch_thresholds = cls(
            site_24h=site_24h,
            all_sites_24h=all_sites_24h,
        )

        mail_recipient_watch_thresholds.additional_properties = d
        return mail_recipient_watch_thresholds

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
