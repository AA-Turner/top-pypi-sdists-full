from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ask_connector_assistant_response_200_proposals_item_change import (
    AskConnectorAssistantResponse200ProposalsItemChange,
)
from ..types import UNSET, Unset

T = TypeVar("T", bound="AskConnectorAssistantResponse200ProposalsItem")


@_attrs_define
class AskConnectorAssistantResponse200ProposalsItem:
    """
    Attributes:
        id (UUID):
        change (AskConnectorAssistantResponse200ProposalsItemChange):
        why (str):
        plugin (str | Unset): The plugin's file (deactivate_plugin only), one the site listed as active.
        plugin_name (str | Unset):
    """

    id: UUID
    change: AskConnectorAssistantResponse200ProposalsItemChange
    why: str
    plugin: str | Unset = UNSET
    plugin_name: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        change = self.change.value

        why = self.why

        plugin = self.plugin

        plugin_name = self.plugin_name

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "change": change,
                "why": why,
            }
        )
        if plugin is not UNSET:
            field_dict["plugin"] = plugin
        if plugin_name is not UNSET:
            field_dict["plugin_name"] = plugin_name

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        change = AskConnectorAssistantResponse200ProposalsItemChange(d.pop("change"))

        why = d.pop("why")

        plugin = d.pop("plugin", UNSET)

        plugin_name = d.pop("plugin_name", UNSET)

        ask_connector_assistant_response_200_proposals_item = cls(
            id=id,
            change=change,
            why=why,
            plugin=plugin,
            plugin_name=plugin_name,
        )

        ask_connector_assistant_response_200_proposals_item.additional_properties = d
        return ask_connector_assistant_response_200_proposals_item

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
