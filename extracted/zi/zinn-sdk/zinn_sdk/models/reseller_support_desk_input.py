from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="ResellerSupportDeskInput")


@_attrs_define
class ResellerSupportDeskInput:
    """
    Attributes:
        enabled (bool | Unset):
        ai_enabled (bool | Unset):
        ai_provider (str | Unset):
        website_url (str | Unset):
        instructions (str | Unset):
        knowledge (str | Unset):
    """

    enabled: bool | Unset = UNSET
    ai_enabled: bool | Unset = UNSET
    ai_provider: str | Unset = UNSET
    website_url: str | Unset = UNSET
    instructions: str | Unset = UNSET
    knowledge: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        ai_enabled = self.ai_enabled

        ai_provider = self.ai_provider

        website_url = self.website_url

        instructions = self.instructions

        knowledge = self.knowledge

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if ai_enabled is not UNSET:
            field_dict["ai_enabled"] = ai_enabled
        if ai_provider is not UNSET:
            field_dict["ai_provider"] = ai_provider
        if website_url is not UNSET:
            field_dict["website_url"] = website_url
        if instructions is not UNSET:
            field_dict["instructions"] = instructions
        if knowledge is not UNSET:
            field_dict["knowledge"] = knowledge

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled", UNSET)

        ai_enabled = d.pop("ai_enabled", UNSET)

        ai_provider = d.pop("ai_provider", UNSET)

        website_url = d.pop("website_url", UNSET)

        instructions = d.pop("instructions", UNSET)

        knowledge = d.pop("knowledge", UNSET)

        reseller_support_desk_input = cls(
            enabled=enabled,
            ai_enabled=ai_enabled,
            ai_provider=ai_provider,
            website_url=website_url,
            instructions=instructions,
            knowledge=knowledge,
        )

        return reseller_support_desk_input
