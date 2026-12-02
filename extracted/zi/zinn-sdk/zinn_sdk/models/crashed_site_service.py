from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.crashed_site_service_scope import CrashedSiteServiceScope
from ..models.crashed_site_service_service import CrashedSiteServiceService

T = TypeVar("T", bound="CrashedSiteService")


@_attrs_define
class CrashedSiteService:
    """One site currently carrying a crashed service.

    Attributes:
        site_id (UUID):
        domain (str):
        service (CrashedSiteServiceService):
        unit (str):
        scope (CrashedSiteServiceScope):
        detail (str):
        vendor (str):
    """

    site_id: UUID
    domain: str
    service: CrashedSiteServiceService
    unit: str
    scope: CrashedSiteServiceScope
    detail: str
    vendor: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        domain = self.domain

        service = self.service.value

        unit = self.unit

        scope = self.scope.value

        detail = self.detail

        vendor = self.vendor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "siteId": site_id,
                "domain": domain,
                "service": service,
                "unit": unit,
                "scope": scope,
                "detail": detail,
                "vendor": vendor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("siteId"))

        domain = d.pop("domain")

        service = CrashedSiteServiceService(d.pop("service"))

        unit = d.pop("unit")

        scope = CrashedSiteServiceScope(d.pop("scope"))

        detail = d.pop("detail")

        vendor = d.pop("vendor")

        crashed_site_service = cls(
            site_id=site_id,
            domain=domain,
            service=service,
            unit=unit,
            scope=scope,
            detail=detail,
            vendor=vendor,
        )

        crashed_site_service.additional_properties = d
        return crashed_site_service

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
