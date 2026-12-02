from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.set_site_offsite_body_retention_days import SetSiteOffsiteBodyRetentionDays
from ..types import UNSET, Unset

T = TypeVar("T", bound="SetSiteOffsiteBody")


@_attrs_define
class SetSiteOffsiteBody:
    """
    Attributes:
        destination_id (UUID):
        retention_days (SetSiteOffsiteBodyRetentionDays):
        enabled (bool | Unset):  Default: True.
    """

    destination_id: UUID
    retention_days: SetSiteOffsiteBodyRetentionDays
    enabled: bool | Unset = True
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        destination_id = str(self.destination_id)

        retention_days = self.retention_days.value

        enabled = self.enabled

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "destination_id": destination_id,
                "retention_days": retention_days,
            }
        )
        if enabled is not UNSET:
            field_dict["enabled"] = enabled

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        destination_id = UUID(d.pop("destination_id"))

        retention_days = SetSiteOffsiteBodyRetentionDays(d.pop("retention_days"))

        enabled = d.pop("enabled", UNSET)

        set_site_offsite_body = cls(
            destination_id=destination_id,
            retention_days=retention_days,
            enabled=enabled,
        )

        set_site_offsite_body.additional_properties = d
        return set_site_offsite_body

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
