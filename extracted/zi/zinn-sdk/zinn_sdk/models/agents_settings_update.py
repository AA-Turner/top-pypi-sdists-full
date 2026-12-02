from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AgentsSettingsUpdate")


@_attrs_define
class AgentsSettingsUpdate:
    """
    Attributes:
        enabled (bool | Unset):
        pilot_org_ids (list[UUID] | Unset):
        max_agents_per_org (int | Unset):
    """

    enabled: bool | Unset = UNSET
    pilot_org_ids: list[UUID] | Unset = UNSET
    max_agents_per_org: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        pilot_org_ids: list[str] | Unset = UNSET
        if not isinstance(self.pilot_org_ids, Unset):
            pilot_org_ids = []
            for pilot_org_ids_item_data in self.pilot_org_ids:
                pilot_org_ids_item = str(pilot_org_ids_item_data)
                pilot_org_ids.append(pilot_org_ids_item)

        max_agents_per_org = self.max_agents_per_org

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if pilot_org_ids is not UNSET:
            field_dict["pilot_org_ids"] = pilot_org_ids
        if max_agents_per_org is not UNSET:
            field_dict["max_agents_per_org"] = max_agents_per_org

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled", UNSET)

        _pilot_org_ids = d.pop("pilot_org_ids", UNSET)
        pilot_org_ids: list[UUID] | Unset = UNSET
        if _pilot_org_ids is not UNSET:
            pilot_org_ids = []
            for pilot_org_ids_item_data in _pilot_org_ids:
                pilot_org_ids_item = UUID(pilot_org_ids_item_data)

                pilot_org_ids.append(pilot_org_ids_item)

        max_agents_per_org = d.pop("max_agents_per_org", UNSET)

        agents_settings_update = cls(
            enabled=enabled,
            pilot_org_ids=pilot_org_ids,
            max_agents_per_org=max_agents_per_org,
        )

        agents_settings_update.additional_properties = d
        return agents_settings_update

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
