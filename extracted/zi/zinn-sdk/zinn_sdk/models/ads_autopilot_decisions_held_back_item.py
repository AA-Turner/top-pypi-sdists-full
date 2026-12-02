from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_autopilot_decisions_held_back_item_code import AdsAutopilotDecisionsHeldBackItemCode
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsAutopilotDecisionsHeldBackItem")


@_attrs_define
class AdsAutopilotDecisionsHeldBackItem:
    """
    Attributes:
        code (AdsAutopilotDecisionsHeldBackItemCode | Unset):
        campaign_id (str | Unset):
        keyword (str | Unset):
        action_class (str | Unset):
        connection_id (UUID | Unset):
        path (str | Unset):
        at (datetime.datetime | Unset):
    """

    code: AdsAutopilotDecisionsHeldBackItemCode | Unset = UNSET
    campaign_id: str | Unset = UNSET
    keyword: str | Unset = UNSET
    action_class: str | Unset = UNSET
    connection_id: UUID | Unset = UNSET
    path: str | Unset = UNSET
    at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code: str | Unset = UNSET
        if not isinstance(self.code, Unset):
            code = self.code.value

        campaign_id = self.campaign_id

        keyword = self.keyword

        action_class = self.action_class

        connection_id: str | Unset = UNSET
        if not isinstance(self.connection_id, Unset):
            connection_id = str(self.connection_id)

        path = self.path

        at: str | Unset = UNSET
        if not isinstance(self.at, Unset):
            at = self.at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if code is not UNSET:
            field_dict["code"] = code
        if campaign_id is not UNSET:
            field_dict["campaign_id"] = campaign_id
        if keyword is not UNSET:
            field_dict["keyword"] = keyword
        if action_class is not UNSET:
            field_dict["action_class"] = action_class
        if connection_id is not UNSET:
            field_dict["connection_id"] = connection_id
        if path is not UNSET:
            field_dict["path"] = path
        if at is not UNSET:
            field_dict["at"] = at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _code = d.pop("code", UNSET)
        code: AdsAutopilotDecisionsHeldBackItemCode | Unset
        if isinstance(_code, Unset):
            code = UNSET
        else:
            code = AdsAutopilotDecisionsHeldBackItemCode(_code)

        campaign_id = d.pop("campaign_id", UNSET)

        keyword = d.pop("keyword", UNSET)

        action_class = d.pop("action_class", UNSET)

        _connection_id = d.pop("connection_id", UNSET)
        connection_id: UUID | Unset
        if isinstance(_connection_id, Unset):
            connection_id = UNSET
        else:
            connection_id = UUID(_connection_id)

        path = d.pop("path", UNSET)

        _at = d.pop("at", UNSET)
        at: datetime.datetime | Unset
        if isinstance(_at, Unset):
            at = UNSET
        else:
            at = datetime.datetime.fromisoformat(_at)

        ads_autopilot_decisions_held_back_item = cls(
            code=code,
            campaign_id=campaign_id,
            keyword=keyword,
            action_class=action_class,
            connection_id=connection_id,
            path=path,
            at=at,
        )

        ads_autopilot_decisions_held_back_item.additional_properties = d
        return ads_autopilot_decisions_held_back_item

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
