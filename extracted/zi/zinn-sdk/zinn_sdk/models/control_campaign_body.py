from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..models.control_campaign_body_action import ControlCampaignBodyAction
from ..types import UNSET, Unset

T = TypeVar("T", bound="ControlCampaignBody")


@_attrs_define
class ControlCampaignBody:
    """
    Attributes:
        action (ControlCampaignBodyAction):
        org_id (UUID | Unset):
    """

    action: ControlCampaignBodyAction
    org_id: UUID | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        action = self.action.value

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "action": action,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        action = ControlCampaignBodyAction(d.pop("action"))

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        control_campaign_body = cls(
            action=action,
            org_id=org_id,
        )

        return control_campaign_body
