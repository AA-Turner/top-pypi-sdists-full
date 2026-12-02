from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="McpConnectionCreatedConfig")


@_attrs_define
class McpConnectionCreatedConfig:
    """A paste-ready config for the connection's `client`, embedding the endpoint and token. The shape differs per client:
    Claude Code gets an `http`-typed server, Cursor a `url` + `headers` server, and Claude Desktop a local `zinnector
    mcp` bridge with the token in `env` (Desktop cannot express a remote server with a header).

    """

    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        mcp_connection_created_config = cls()

        mcp_connection_created_config.additional_properties = d
        return mcp_connection_created_config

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
