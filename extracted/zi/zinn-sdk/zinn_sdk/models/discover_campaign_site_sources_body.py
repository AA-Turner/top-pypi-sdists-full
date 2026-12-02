from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="DiscoverCampaignSiteSourcesBody")


@_attrs_define
class DiscoverCampaignSiteSourcesBody:
    """
    Attributes:
        site_id (UUID):
        hint (str | Unset): What the customer calls the people (e.g. 'members').
        ai (bool | Unset):  Default: False.
    """

    site_id: UUID
    hint: str | Unset = UNSET
    ai: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        hint = self.hint

        ai = self.ai

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
            }
        )
        if hint is not UNSET:
            field_dict["hint"] = hint
        if ai is not UNSET:
            field_dict["ai"] = ai

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        hint = d.pop("hint", UNSET)

        ai = d.pop("ai", UNSET)

        discover_campaign_site_sources_body = cls(
            site_id=site_id,
            hint=hint,
            ai=ai,
        )

        discover_campaign_site_sources_body.additional_properties = d
        return discover_campaign_site_sources_body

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
