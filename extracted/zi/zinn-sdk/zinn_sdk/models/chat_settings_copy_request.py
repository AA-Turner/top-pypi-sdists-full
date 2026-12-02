from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ChatSettingsCopyRequest")


@_attrs_define
class ChatSettingsCopyRequest:
    """
    Attributes:
        target_widget_ids (list[UUID] | Unset):
        target_site_ids (list[UUID] | Unset): Sites to copy to. A site with no chat gets one, created switched off.
        dry_run (bool | Unset):
    """

    target_widget_ids: list[UUID] | Unset = UNSET
    target_site_ids: list[UUID] | Unset = UNSET
    dry_run: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        target_widget_ids: list[str] | Unset = UNSET
        if not isinstance(self.target_widget_ids, Unset):
            target_widget_ids = []
            for target_widget_ids_item_data in self.target_widget_ids:
                target_widget_ids_item = str(target_widget_ids_item_data)
                target_widget_ids.append(target_widget_ids_item)

        target_site_ids: list[str] | Unset = UNSET
        if not isinstance(self.target_site_ids, Unset):
            target_site_ids = []
            for target_site_ids_item_data in self.target_site_ids:
                target_site_ids_item = str(target_site_ids_item_data)
                target_site_ids.append(target_site_ids_item)

        dry_run = self.dry_run

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if target_widget_ids is not UNSET:
            field_dict["target_widget_ids"] = target_widget_ids
        if target_site_ids is not UNSET:
            field_dict["target_site_ids"] = target_site_ids
        if dry_run is not UNSET:
            field_dict["dry_run"] = dry_run

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _target_widget_ids = d.pop("target_widget_ids", UNSET)
        target_widget_ids: list[UUID] | Unset = UNSET
        if _target_widget_ids is not UNSET:
            target_widget_ids = []
            for target_widget_ids_item_data in _target_widget_ids:
                target_widget_ids_item = UUID(target_widget_ids_item_data)

                target_widget_ids.append(target_widget_ids_item)

        _target_site_ids = d.pop("target_site_ids", UNSET)
        target_site_ids: list[UUID] | Unset = UNSET
        if _target_site_ids is not UNSET:
            target_site_ids = []
            for target_site_ids_item_data in _target_site_ids:
                target_site_ids_item = UUID(target_site_ids_item_data)

                target_site_ids.append(target_site_ids_item)

        dry_run = d.pop("dry_run", UNSET)

        chat_settings_copy_request = cls(
            target_widget_ids=target_widget_ids,
            target_site_ids=target_site_ids,
            dry_run=dry_run,
        )

        chat_settings_copy_request.additional_properties = d
        return chat_settings_copy_request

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
