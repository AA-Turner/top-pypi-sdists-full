from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="BoardPlatformEventSpec")


@_attrs_define
class BoardPlatformEventSpec:
    """
    Attributes:
        key (str):
        group (str):
        suggests_client_visible (bool | Unset):
    """

    key: str
    group: str
    suggests_client_visible: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        group = self.group

        suggests_client_visible = self.suggests_client_visible

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "group": group,
            }
        )
        if suggests_client_visible is not UNSET:
            field_dict["suggests_client_visible"] = suggests_client_visible

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        group = d.pop("group")

        suggests_client_visible = d.pop("suggests_client_visible", UNSET)

        board_platform_event_spec = cls(
            key=key,
            group=group,
            suggests_client_visible=suggests_client_visible,
        )

        board_platform_event_spec.additional_properties = d
        return board_platform_event_spec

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
