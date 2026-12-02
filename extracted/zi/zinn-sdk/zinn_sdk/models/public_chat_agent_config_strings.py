from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PublicChatAgentConfigStrings")


@_attrs_define
class PublicChatAgentConfigStrings:
    """The widget's own words — button labels, placeholder, greeting fallback, error line — in the language asked for by
    `?locale=` (the nearest of the 58 site locales, else English). ⛔ Served here so the embed script carries no language
    data (§2.19, §2.22).

    """

    additional_properties: dict[str, str] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        public_chat_agent_config_strings = cls()

        public_chat_agent_config_strings.additional_properties = d
        return public_chat_agent_config_strings

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> str:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: str) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
