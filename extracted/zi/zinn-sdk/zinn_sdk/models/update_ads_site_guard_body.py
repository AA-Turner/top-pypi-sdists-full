from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="UpdateAdsSiteGuardBody")


@_attrs_define
class UpdateAdsSiteGuardBody:
    """
    Attributes:
        enabled (bool | Unset):
        campaign_ids (list[str] | Unset):
    """

    enabled: bool | Unset = UNSET
    campaign_ids: list[str] | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        campaign_ids: list[str] | Unset = UNSET
        if not isinstance(self.campaign_ids, Unset):
            campaign_ids = self.campaign_ids

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if campaign_ids is not UNSET:
            field_dict["campaign_ids"] = campaign_ids

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled", UNSET)

        campaign_ids = cast(list[str], d.pop("campaign_ids", UNSET))

        update_ads_site_guard_body = cls(
            enabled=enabled,
            campaign_ids=campaign_ids,
        )

        return update_ads_site_guard_body
