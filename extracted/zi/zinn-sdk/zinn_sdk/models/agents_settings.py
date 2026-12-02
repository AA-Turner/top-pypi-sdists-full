from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AgentsSettings")


@_attrs_define
class AgentsSettings:
    """
    Attributes:
        enabled (bool):
        pilot_org_ids (list[UUID]):
        max_agents_per_org (int):
        runtime_class (str):
        dedicated_pool (bool):
    """

    enabled: bool
    pilot_org_ids: list[UUID]
    max_agents_per_org: int
    runtime_class: str
    dedicated_pool: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        pilot_org_ids = []
        for pilot_org_ids_item_data in self.pilot_org_ids:
            pilot_org_ids_item = str(pilot_org_ids_item_data)
            pilot_org_ids.append(pilot_org_ids_item)

        max_agents_per_org = self.max_agents_per_org

        runtime_class = self.runtime_class

        dedicated_pool = self.dedicated_pool

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "enabled": enabled,
                "pilot_org_ids": pilot_org_ids,
                "max_agents_per_org": max_agents_per_org,
                "runtime_class": runtime_class,
                "dedicated_pool": dedicated_pool,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled")

        pilot_org_ids = []
        _pilot_org_ids = d.pop("pilot_org_ids")
        for pilot_org_ids_item_data in _pilot_org_ids:
            pilot_org_ids_item = UUID(pilot_org_ids_item_data)

            pilot_org_ids.append(pilot_org_ids_item)

        max_agents_per_org = d.pop("max_agents_per_org")

        runtime_class = d.pop("runtime_class")

        dedicated_pool = d.pop("dedicated_pool")

        agents_settings = cls(
            enabled=enabled,
            pilot_org_ids=pilot_org_ids,
            max_agents_per_org=max_agents_per_org,
            runtime_class=runtime_class,
            dedicated_pool=dedicated_pool,
        )

        agents_settings.additional_properties = d
        return agents_settings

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
