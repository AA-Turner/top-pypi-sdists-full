from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AgentStatus")


@_attrs_define
class AgentStatus:
    """The agent's live capability. Read alongside the activity list so an empty history can be told apart from disabled
    access.

        Attributes:
            enabled (bool): The kill switch. False ⇒ no agent connection authenticates at all.
            kill_switch_env (str): The environment variable that flips `enabled`, named so staff need not look it up.
            tool_count (int):
            read_tools (list[str]):
            enabled_write_tools (list[str]): Write tools whose own per-tool flag is currently on.
            disabled_write_tools (list[str]): Write tools registered but not enabled — present, and inert.
            active_connections (int):
    """

    enabled: bool
    kill_switch_env: str
    tool_count: int
    read_tools: list[str]
    enabled_write_tools: list[str]
    disabled_write_tools: list[str]
    active_connections: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        kill_switch_env = self.kill_switch_env

        tool_count = self.tool_count

        read_tools = self.read_tools

        enabled_write_tools = self.enabled_write_tools

        disabled_write_tools = self.disabled_write_tools

        active_connections = self.active_connections

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "enabled": enabled,
                "kill_switch_env": kill_switch_env,
                "tool_count": tool_count,
                "read_tools": read_tools,
                "enabled_write_tools": enabled_write_tools,
                "disabled_write_tools": disabled_write_tools,
                "active_connections": active_connections,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled")

        kill_switch_env = d.pop("kill_switch_env")

        tool_count = d.pop("tool_count")

        read_tools = cast(list[str], d.pop("read_tools"))

        enabled_write_tools = cast(list[str], d.pop("enabled_write_tools"))

        disabled_write_tools = cast(list[str], d.pop("disabled_write_tools"))

        active_connections = d.pop("active_connections")

        agent_status = cls(
            enabled=enabled,
            kill_switch_env=kill_switch_env,
            tool_count=tool_count,
            read_tools=read_tools,
            enabled_write_tools=enabled_write_tools,
            disabled_write_tools=disabled_write_tools,
            active_connections=active_connections,
        )

        agent_status.additional_properties = d
        return agent_status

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
