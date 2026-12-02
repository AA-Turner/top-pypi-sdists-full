from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.chat_agent_update_launcher_position import ChatAgentUpdateLauncherPosition
from ..models.chat_agent_update_status import ChatAgentUpdateStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="ChatAgentUpdate")


@_attrs_define
class ChatAgentUpdate:
    """Any subset of the agent's settings. Every field is optional.

    Attributes:
        name (str | Unset):
        greeting (str | Unset):
        persona (str | Unset):
        brand_colour (str | Unset):
        launcher_position (ChatAgentUpdateLauncherPosition | Unset):
        handoff_enabled (bool | Unset):
        status (ChatAgentUpdateStatus | Unset):
        allowed_origins (list[str] | Unset):
        monthly_message_cap (int | Unset):
    """

    name: str | Unset = UNSET
    greeting: str | Unset = UNSET
    persona: str | Unset = UNSET
    brand_colour: str | Unset = UNSET
    launcher_position: ChatAgentUpdateLauncherPosition | Unset = UNSET
    handoff_enabled: bool | Unset = UNSET
    status: ChatAgentUpdateStatus | Unset = UNSET
    allowed_origins: list[str] | Unset = UNSET
    monthly_message_cap: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        greeting = self.greeting

        persona = self.persona

        brand_colour = self.brand_colour

        launcher_position: str | Unset = UNSET
        if not isinstance(self.launcher_position, Unset):
            launcher_position = self.launcher_position.value

        handoff_enabled = self.handoff_enabled

        status: str | Unset = UNSET
        if not isinstance(self.status, Unset):
            status = self.status.value

        allowed_origins: list[str] | Unset = UNSET
        if not isinstance(self.allowed_origins, Unset):
            allowed_origins = self.allowed_origins

        monthly_message_cap = self.monthly_message_cap

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if greeting is not UNSET:
            field_dict["greeting"] = greeting
        if persona is not UNSET:
            field_dict["persona"] = persona
        if brand_colour is not UNSET:
            field_dict["brand_colour"] = brand_colour
        if launcher_position is not UNSET:
            field_dict["launcher_position"] = launcher_position
        if handoff_enabled is not UNSET:
            field_dict["handoff_enabled"] = handoff_enabled
        if status is not UNSET:
            field_dict["status"] = status
        if allowed_origins is not UNSET:
            field_dict["allowed_origins"] = allowed_origins
        if monthly_message_cap is not UNSET:
            field_dict["monthly_message_cap"] = monthly_message_cap

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name", UNSET)

        greeting = d.pop("greeting", UNSET)

        persona = d.pop("persona", UNSET)

        brand_colour = d.pop("brand_colour", UNSET)

        _launcher_position = d.pop("launcher_position", UNSET)
        launcher_position: ChatAgentUpdateLauncherPosition | Unset
        if isinstance(_launcher_position, Unset):
            launcher_position = UNSET
        else:
            launcher_position = ChatAgentUpdateLauncherPosition(_launcher_position)

        handoff_enabled = d.pop("handoff_enabled", UNSET)

        _status = d.pop("status", UNSET)
        status: ChatAgentUpdateStatus | Unset
        if isinstance(_status, Unset):
            status = UNSET
        else:
            status = ChatAgentUpdateStatus(_status)

        allowed_origins = cast(list[str], d.pop("allowed_origins", UNSET))

        monthly_message_cap = d.pop("monthly_message_cap", UNSET)

        chat_agent_update = cls(
            name=name,
            greeting=greeting,
            persona=persona,
            brand_colour=brand_colour,
            launcher_position=launcher_position,
            handoff_enabled=handoff_enabled,
            status=status,
            allowed_origins=allowed_origins,
            monthly_message_cap=monthly_message_cap,
        )

        chat_agent_update.additional_properties = d
        return chat_agent_update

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
