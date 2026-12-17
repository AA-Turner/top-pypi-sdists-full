from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PartnerSeoAutopilotOrderPreviewSiteType1")


@_attrs_define
class PartnerSeoAutopilotOrderPreviewSiteType1:
    """
    Attributes:
        host (str):
        site_id (UUID):
    """

    host: str
    site_id: UUID
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        host = self.host

        site_id = str(self.site_id)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "host": host,
                "site_id": site_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        host = d.pop("host")

        site_id = UUID(d.pop("site_id"))

        partner_seo_autopilot_order_preview_site_type_1 = cls(
            host=host,
            site_id=site_id,
        )

        partner_seo_autopilot_order_preview_site_type_1.additional_properties = d
        return partner_seo_autopilot_order_preview_site_type_1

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
