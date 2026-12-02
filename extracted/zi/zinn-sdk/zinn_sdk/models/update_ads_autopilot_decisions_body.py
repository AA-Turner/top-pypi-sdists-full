from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="UpdateAdsAutopilotDecisionsBody")


@_attrs_define
class UpdateAdsAutopilotDecisionsBody:
    """
    Attributes:
        org_id (UUID | Unset):
        pinned_campaigns (list[str] | Unset):
        held_campaigns (list[str] | Unset):
        protected_keywords (list[str] | Unset):
    """

    org_id: UUID | Unset = UNSET
    pinned_campaigns: list[str] | Unset = UNSET
    held_campaigns: list[str] | Unset = UNSET
    protected_keywords: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        pinned_campaigns: list[str] | Unset = UNSET
        if not isinstance(self.pinned_campaigns, Unset):
            pinned_campaigns = self.pinned_campaigns

        held_campaigns: list[str] | Unset = UNSET
        if not isinstance(self.held_campaigns, Unset):
            held_campaigns = self.held_campaigns

        protected_keywords: list[str] | Unset = UNSET
        if not isinstance(self.protected_keywords, Unset):
            protected_keywords = self.protected_keywords

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if pinned_campaigns is not UNSET:
            field_dict["pinned_campaigns"] = pinned_campaigns
        if held_campaigns is not UNSET:
            field_dict["held_campaigns"] = held_campaigns
        if protected_keywords is not UNSET:
            field_dict["protected_keywords"] = protected_keywords

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        pinned_campaigns = cast(list[str], d.pop("pinned_campaigns", UNSET))

        held_campaigns = cast(list[str], d.pop("held_campaigns", UNSET))

        protected_keywords = cast(list[str], d.pop("protected_keywords", UNSET))

        update_ads_autopilot_decisions_body = cls(
            org_id=org_id,
            pinned_campaigns=pinned_campaigns,
            held_campaigns=held_campaigns,
            protected_keywords=protected_keywords,
        )

        update_ads_autopilot_decisions_body.additional_properties = d
        return update_ads_autopilot_decisions_body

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
