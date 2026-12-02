from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="CampaignSegmentPreviewSampleItem")


@_attrs_define
class CampaignSegmentPreviewSampleItem:
    """
    Attributes:
        org_id (UUID):
        address (str):
        org_name (str | Unset):
        display_name (str | Unset):
        locale (str | Unset):
        plan_name (str | Unset):
        country (str | Unset):
    """

    org_id: UUID
    address: str
    org_name: str | Unset = UNSET
    display_name: str | Unset = UNSET
    locale: str | Unset = UNSET
    plan_name: str | Unset = UNSET
    country: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        address = self.address

        org_name = self.org_name

        display_name = self.display_name

        locale = self.locale

        plan_name = self.plan_name

        country = self.country

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "address": address,
            }
        )
        if org_name is not UNSET:
            field_dict["org_name"] = org_name
        if display_name is not UNSET:
            field_dict["display_name"] = display_name
        if locale is not UNSET:
            field_dict["locale"] = locale
        if plan_name is not UNSET:
            field_dict["plan_name"] = plan_name
        if country is not UNSET:
            field_dict["country"] = country

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        address = d.pop("address")

        org_name = d.pop("org_name", UNSET)

        display_name = d.pop("display_name", UNSET)

        locale = d.pop("locale", UNSET)

        plan_name = d.pop("plan_name", UNSET)

        country = d.pop("country", UNSET)

        campaign_segment_preview_sample_item = cls(
            org_id=org_id,
            address=address,
            org_name=org_name,
            display_name=display_name,
            locale=locale,
            plan_name=plan_name,
            country=country,
        )

        campaign_segment_preview_sample_item.additional_properties = d
        return campaign_segment_preview_sample_item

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
