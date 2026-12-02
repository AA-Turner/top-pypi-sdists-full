from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.suppressed_site_service_service import SuppressedSiteServiceService

T = TypeVar("T", bound="SuppressedSiteService")


@_attrs_define
class SuppressedSiteService:
    """One site and service the loop guard has stopped restarting.

    Attributes:
        site_id (UUID):
        service (SuppressedSiteServiceService):
        suppressed (int): How many attempts were refused inside the current window.
    """

    site_id: UUID
    service: SuppressedSiteServiceService
    suppressed: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        service = self.service.value

        suppressed = self.suppressed

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "siteId": site_id,
                "service": service,
                "suppressed": suppressed,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("siteId"))

        service = SuppressedSiteServiceService(d.pop("service"))

        suppressed = d.pop("suppressed")

        suppressed_site_service = cls(
            site_id=site_id,
            service=service,
            suppressed=suppressed,
        )

        suppressed_site_service.additional_properties = d
        return suppressed_site_service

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
