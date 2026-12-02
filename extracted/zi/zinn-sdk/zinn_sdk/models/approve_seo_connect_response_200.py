from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.approve_seo_connect_response_200_status import ApproveSeoConnectResponse200Status

if TYPE_CHECKING:
    from ..models.seo_connection_org import SeoConnectionOrg


T = TypeVar("T", bound="ApproveSeoConnectResponse200")


@_attrs_define
class ApproveSeoConnectResponse200:
    """
    Attributes:
        status (ApproveSeoConnectResponse200Status):
        site_url (str):
        org (SeoConnectionOrg):
    """

    status: ApproveSeoConnectResponse200Status
    site_url: str
    org: SeoConnectionOrg
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status.value

        site_url = self.site_url

        org = self.org.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
                "site_url": site_url,
                "org": org,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_connection_org import SeoConnectionOrg  # noqa: PLC0415

        d = dict(src_dict)
        status = ApproveSeoConnectResponse200Status(d.pop("status"))

        site_url = d.pop("site_url")

        org = SeoConnectionOrg.from_dict(d.pop("org"))

        approve_seo_connect_response_200 = cls(
            status=status,
            site_url=site_url,
            org=org,
        )

        approve_seo_connect_response_200.additional_properties = d
        return approve_seo_connect_response_200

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
