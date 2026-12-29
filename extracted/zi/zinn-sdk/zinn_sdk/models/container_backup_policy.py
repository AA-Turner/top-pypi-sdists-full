from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ContainerBackupPolicy")


@_attrs_define
class ContainerBackupPolicy:
    """The storage-disk backup entitlement of a container plan (ZDQ-01).

    Attributes:
        every_days (int): Days between automatic backups.
        keep_auto (int): Automatic backups kept.
        keep_on_demand (int): On-demand backups held at once.
    """

    every_days: int
    keep_auto: int
    keep_on_demand: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        every_days = self.every_days

        keep_auto = self.keep_auto

        keep_on_demand = self.keep_on_demand

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "every_days": every_days,
                "keep_auto": keep_auto,
                "keep_on_demand": keep_on_demand,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        every_days = d.pop("every_days")

        keep_auto = d.pop("keep_auto")

        keep_on_demand = d.pop("keep_on_demand")

        container_backup_policy = cls(
            every_days=every_days,
            keep_auto=keep_auto,
            keep_on_demand=keep_on_demand,
        )

        container_backup_policy.additional_properties = d
        return container_backup_policy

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
