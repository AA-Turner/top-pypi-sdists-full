from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ToolkitStatus")


@_attrs_define
class ToolkitStatus:
    """Whether the person has an account of a toolkit the tools come from.

    Attributes:
        toolkit (str):
        connected (bool):
        message (str | Unset): What it means for the agent: connected, or for the person to connect.
    """

    toolkit: str
    connected: bool
    message: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        toolkit = self.toolkit

        connected = self.connected

        message = self.message

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "toolkit": toolkit,
                "connected": connected,
            }
        )
        if message is not UNSET:
            field_dict["message"] = message

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        toolkit = d.pop("toolkit")

        connected = d.pop("connected")

        message = d.pop("message", UNSET)

        toolkit_status = cls(
            toolkit=toolkit,
            connected=connected,
            message=message,
        )

        toolkit_status.additional_properties = d
        return toolkit_status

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
