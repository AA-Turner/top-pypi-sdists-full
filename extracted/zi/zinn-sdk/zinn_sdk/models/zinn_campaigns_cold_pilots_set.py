from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ZinnCampaignsColdPilotsSet")


@_attrs_define
class ZinnCampaignsColdPilotsSet:
    """
    Attributes:
        pilot_org_ids (list[UUID]):
    """

    pilot_org_ids: list[UUID]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        pilot_org_ids = []
        for pilot_org_ids_item_data in self.pilot_org_ids:
            pilot_org_ids_item = str(pilot_org_ids_item_data)
            pilot_org_ids.append(pilot_org_ids_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "pilot_org_ids": pilot_org_ids,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        pilot_org_ids = []
        _pilot_org_ids = d.pop("pilot_org_ids")
        for pilot_org_ids_item_data in _pilot_org_ids:
            pilot_org_ids_item = UUID(pilot_org_ids_item_data)

            pilot_org_ids.append(pilot_org_ids_item)

        zinn_campaigns_cold_pilots_set = cls(
            pilot_org_ids=pilot_org_ids,
        )

        zinn_campaigns_cold_pilots_set.additional_properties = d
        return zinn_campaigns_cold_pilots_set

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
