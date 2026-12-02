from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_lifecycle_org_source_class import AdminLifecycleOrgSourceClass

T = TypeVar("T", bound="AdminLifecycleOrgSource")


@_attrs_define
class AdminLifecycleOrgSource:
    """Where the org ORIGINALLY came from (its first touch). A click id's value is never returned.

    Attributes:
        class_ (AdminLifecycleOrgSourceClass):
        channel (str): The acquisition channel's English name (empty when nothing was recorded).
        utm_source (str):
        utm_medium (str):
        utm_campaign (str):
        gclid (bool): A Google click id (gclid
    """

    class_: AdminLifecycleOrgSourceClass
    channel: str
    utm_source: str
    utm_medium: str
    utm_campaign: str
    gclid: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        class_ = self.class_.value

        channel = self.channel

        utm_source = self.utm_source

        utm_medium = self.utm_medium

        utm_campaign = self.utm_campaign

        gclid = self.gclid

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "class": class_,
                "channel": channel,
                "utm_source": utm_source,
                "utm_medium": utm_medium,
                "utm_campaign": utm_campaign,
                "gclid": gclid,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        class_ = AdminLifecycleOrgSourceClass(d.pop("class"))

        channel = d.pop("channel")

        utm_source = d.pop("utm_source")

        utm_medium = d.pop("utm_medium")

        utm_campaign = d.pop("utm_campaign")

        gclid = d.pop("gclid")

        admin_lifecycle_org_source = cls(
            class_=class_,
            channel=channel,
            utm_source=utm_source,
            utm_medium=utm_medium,
            utm_campaign=utm_campaign,
            gclid=gclid,
        )

        admin_lifecycle_org_source.additional_properties = d
        return admin_lifecycle_org_source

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
