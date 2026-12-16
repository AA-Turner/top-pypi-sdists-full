from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.social_feed_mode import SocialFeedMode
from ..types import UNSET, Unset

T = TypeVar("T", bound="SocialFeedUpdate")


@_attrs_define
class SocialFeedUpdate:
    """
    Attributes:
        name (str | Unset):
        connection_ids (list[UUID] | Unset):
        mode (SocialFeedMode | Unset):
        enabled (bool | Unset):
        categories (list[str] | Unset):
    """

    name: str | Unset = UNSET
    connection_ids: list[UUID] | Unset = UNSET
    mode: SocialFeedMode | Unset = UNSET
    enabled: bool | Unset = UNSET
    categories: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        connection_ids: list[str] | Unset = UNSET
        if not isinstance(self.connection_ids, Unset):
            connection_ids = []
            for connection_ids_item_data in self.connection_ids:
                connection_ids_item = str(connection_ids_item_data)
                connection_ids.append(connection_ids_item)

        mode: str | Unset = UNSET
        if not isinstance(self.mode, Unset):
            mode = self.mode.value

        enabled = self.enabled

        categories: list[str] | Unset = UNSET
        if not isinstance(self.categories, Unset):
            categories = self.categories

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if connection_ids is not UNSET:
            field_dict["connection_ids"] = connection_ids
        if mode is not UNSET:
            field_dict["mode"] = mode
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if categories is not UNSET:
            field_dict["categories"] = categories

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name", UNSET)

        _connection_ids = d.pop("connection_ids", UNSET)
        connection_ids: list[UUID] | Unset = UNSET
        if _connection_ids is not UNSET:
            connection_ids = []
            for connection_ids_item_data in _connection_ids:
                connection_ids_item = UUID(connection_ids_item_data)

                connection_ids.append(connection_ids_item)

        _mode = d.pop("mode", UNSET)
        mode: SocialFeedMode | Unset
        if isinstance(_mode, Unset):
            mode = UNSET
        else:
            mode = SocialFeedMode(_mode)

        enabled = d.pop("enabled", UNSET)

        categories = cast(list[str], d.pop("categories", UNSET))

        social_feed_update = cls(
            name=name,
            connection_ids=connection_ids,
            mode=mode,
            enabled=enabled,
            categories=categories,
        )

        social_feed_update.additional_properties = d
        return social_feed_update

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
