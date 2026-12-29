from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ResellerSupportDesk")


@_attrs_define
class ResellerSupportDesk:
    """
    Attributes:
        enabled (bool): You answer your clients' tickets on your desk. Off (the default) sends their tickets to platform
            support.
        ai_enabled (bool):
        ai_provider (str): The provider of your own key the agent uses; empty means your first connected key.
        website_url (str):
        instructions (str):
        knowledge (str):
        connected_providers (list[str]): The providers you have a live AI key of your own for.
        receives_tickets (bool): Whether your clients' tickets reach this desk while it is on. False during a trial
            until you save your own brand; their tickets go to platform support until then.
    """

    enabled: bool
    ai_enabled: bool
    ai_provider: str
    website_url: str
    instructions: str
    knowledge: str
    connected_providers: list[str]
    receives_tickets: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        ai_enabled = self.ai_enabled

        ai_provider = self.ai_provider

        website_url = self.website_url

        instructions = self.instructions

        knowledge = self.knowledge

        connected_providers = self.connected_providers

        receives_tickets = self.receives_tickets

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "enabled": enabled,
                "ai_enabled": ai_enabled,
                "ai_provider": ai_provider,
                "website_url": website_url,
                "instructions": instructions,
                "knowledge": knowledge,
                "connected_providers": connected_providers,
                "receives_tickets": receives_tickets,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled")

        ai_enabled = d.pop("ai_enabled")

        ai_provider = d.pop("ai_provider")

        website_url = d.pop("website_url")

        instructions = d.pop("instructions")

        knowledge = d.pop("knowledge")

        connected_providers = cast(list[str], d.pop("connected_providers"))

        receives_tickets = d.pop("receives_tickets")

        reseller_support_desk = cls(
            enabled=enabled,
            ai_enabled=ai_enabled,
            ai_provider=ai_provider,
            website_url=website_url,
            instructions=instructions,
            knowledge=knowledge,
            connected_providers=connected_providers,
            receives_tickets=receives_tickets,
        )

        reseller_support_desk.additional_properties = d
        return reseller_support_desk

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
