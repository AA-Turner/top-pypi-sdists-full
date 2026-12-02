from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.public_chat_agent_config_launcher_position import PublicChatAgentConfigLauncherPosition
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.public_chat_agent_config_strings import PublicChatAgentConfigStrings


T = TypeVar("T", bound="PublicChatAgentConfig")


@_attrs_define
class PublicChatAgentConfig:
    """Everything the widget needs to draw itself. No identifiers, no secrets.

    Attributes:
        name (str):
        greeting (str):
        brand_colour (str | Unset):
        launcher_position (PublicChatAgentConfigLauncherPosition | Unset):
        handoff_enabled (bool | Unset):
        live_chat_key (str | Unset): CHAT-UNIFY (owner row 31): present only when the site ALSO runs Zinn® Chat, the
            agent may hand over, and that chat accepts this page's origin. The embed then hands the page to the Zinn® Chat
            widget (`/embed/zinn-chat.js`, `data-zinn-chat`), whose assistant answers from this same agent and can pass the
            same conversation to the team: one widget, AI first, then a person. A public key, already visible on the page.
        strings (PublicChatAgentConfigStrings | Unset): The widget's own words — button labels, placeholder, greeting
            fallback, error line — in the language asked for by `?locale=` (the nearest of the 58 site locales, else
            English). ⛔ Served here so the embed script carries no language data (§2.19, §2.22).
    """

    name: str
    greeting: str
    brand_colour: str | Unset = UNSET
    launcher_position: PublicChatAgentConfigLauncherPosition | Unset = UNSET
    handoff_enabled: bool | Unset = UNSET
    live_chat_key: str | Unset = UNSET
    strings: PublicChatAgentConfigStrings | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        greeting = self.greeting

        brand_colour = self.brand_colour

        launcher_position: str | Unset = UNSET
        if not isinstance(self.launcher_position, Unset):
            launcher_position = self.launcher_position.value

        handoff_enabled = self.handoff_enabled

        live_chat_key = self.live_chat_key

        strings: dict[str, Any] | Unset = UNSET
        if not isinstance(self.strings, Unset):
            strings = self.strings.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "greeting": greeting,
            }
        )
        if brand_colour is not UNSET:
            field_dict["brand_colour"] = brand_colour
        if launcher_position is not UNSET:
            field_dict["launcher_position"] = launcher_position
        if handoff_enabled is not UNSET:
            field_dict["handoff_enabled"] = handoff_enabled
        if live_chat_key is not UNSET:
            field_dict["live_chat_key"] = live_chat_key
        if strings is not UNSET:
            field_dict["strings"] = strings

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.public_chat_agent_config_strings import PublicChatAgentConfigStrings  # noqa: PLC0415

        d = dict(src_dict)
        name = d.pop("name")

        greeting = d.pop("greeting")

        brand_colour = d.pop("brand_colour", UNSET)

        _launcher_position = d.pop("launcher_position", UNSET)
        launcher_position: PublicChatAgentConfigLauncherPosition | Unset
        if isinstance(_launcher_position, Unset):
            launcher_position = UNSET
        else:
            launcher_position = PublicChatAgentConfigLauncherPosition(_launcher_position)

        handoff_enabled = d.pop("handoff_enabled", UNSET)

        live_chat_key = d.pop("live_chat_key", UNSET)

        _strings = d.pop("strings", UNSET)
        strings: PublicChatAgentConfigStrings | Unset
        if isinstance(_strings, Unset):
            strings = UNSET
        else:
            strings = PublicChatAgentConfigStrings.from_dict(_strings)

        public_chat_agent_config = cls(
            name=name,
            greeting=greeting,
            brand_colour=brand_colour,
            launcher_position=launcher_position,
            handoff_enabled=handoff_enabled,
            live_chat_key=live_chat_key,
            strings=strings,
        )

        public_chat_agent_config.additional_properties = d
        return public_chat_agent_config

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
