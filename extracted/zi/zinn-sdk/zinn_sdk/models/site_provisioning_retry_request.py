from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteProvisioningRetryRequest")


@_attrs_define
class SiteProvisioningRetryRequest:
    """Optional. Name another network to rebuild on (R42): validated exactly as `createSite` validates the same two fields.
    Only for a `failed` site; omitted, the build is retried on the same network.

        Attributes:
            cdn_vendor (str | Unset):  Example: bunnycdn.
            dns_vendor (str | Unset):  Example: bunny_dns.
            application (str | Unset): PROVFIX r2. The application to build a `failed` PHP application site with, when it
                was created with none (`Site.install.application.required`). One of `Site.install.application.choices`;
                validated by the same checks `createSite` runs. The PHP version stays the site's own when the application
                supports it, otherwise it becomes the newest the application supports. A `422` on a site that already has an
                application, or is not `failed`. Example: phpbb.
    """

    cdn_vendor: str | Unset = UNSET
    dns_vendor: str | Unset = UNSET
    application: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        cdn_vendor = self.cdn_vendor

        dns_vendor = self.dns_vendor

        application = self.application

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if cdn_vendor is not UNSET:
            field_dict["cdn_vendor"] = cdn_vendor
        if dns_vendor is not UNSET:
            field_dict["dns_vendor"] = dns_vendor
        if application is not UNSET:
            field_dict["application"] = application

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        cdn_vendor = d.pop("cdn_vendor", UNSET)

        dns_vendor = d.pop("dns_vendor", UNSET)

        application = d.pop("application", UNSET)

        site_provisioning_retry_request = cls(
            cdn_vendor=cdn_vendor,
            dns_vendor=dns_vendor,
            application=application,
        )

        site_provisioning_retry_request.additional_properties = d
        return site_provisioning_retry_request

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
