from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="CreateAdsSiteGuardBody")


@_attrs_define
class CreateAdsSiteGuardBody:
    """
    Attributes:
        monitor_id (UUID):
        campaign_ids (list[str] | Unset):
    """

    monitor_id: UUID
    campaign_ids: list[str] | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        monitor_id = str(self.monitor_id)

        campaign_ids: list[str] | Unset = UNSET
        if not isinstance(self.campaign_ids, Unset):
            campaign_ids = self.campaign_ids

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "monitor_id": monitor_id,
            }
        )
        if campaign_ids is not UNSET:
            field_dict["campaign_ids"] = campaign_ids

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        monitor_id = UUID(d.pop("monitor_id"))

        campaign_ids = cast(list[str], d.pop("campaign_ids", UNSET))

        create_ads_site_guard_body = cls(
            monitor_id=monitor_id,
            campaign_ids=campaign_ids,
        )

        return create_ads_site_guard_body
