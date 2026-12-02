from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="McpGrantableScope")


@_attrs_define
class McpGrantableScope:
    """
    Attributes:
        scope (str): The RBAC permission key, e.g. `sites.view`. Example: sites.view.
        tools (int): How many registered MCP tools this scope unlocks. Example: 15.
        destructive_tools (int): How many of those tools are destructive and therefore require an explicit confirmation
            on every call. Example: 0.
        held (bool): Whether the caller holds this permission in the target organization. A scope the caller does not
            hold cannot be granted to a connection.
    """

    scope: str
    tools: int
    destructive_tools: int
    held: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        scope = self.scope

        tools = self.tools

        destructive_tools = self.destructive_tools

        held = self.held

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "scope": scope,
                "tools": tools,
                "destructive_tools": destructive_tools,
                "held": held,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        scope = d.pop("scope")

        tools = d.pop("tools")

        destructive_tools = d.pop("destructive_tools")

        held = d.pop("held")

        mcp_grantable_scope = cls(
            scope=scope,
            tools=tools,
            destructive_tools=destructive_tools,
            held=held,
        )

        mcp_grantable_scope.additional_properties = d
        return mcp_grantable_scope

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
