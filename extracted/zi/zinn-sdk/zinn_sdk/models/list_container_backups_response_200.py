from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.container_backup import ContainerBackup
    from ..models.container_backup_policy import ContainerBackupPolicy


T = TypeVar("T", bound="ListContainerBackupsResponse200")


@_attrs_define
class ListContainerBackupsResponse200:
    """
    Attributes:
        volume (bool):
        policy (ContainerBackupPolicy): The storage-disk backup entitlement of a container plan (ZDQ-01).
        results (list[ContainerBackup]):
    """

    volume: bool
    policy: ContainerBackupPolicy
    results: list[ContainerBackup]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        volume = self.volume

        policy = self.policy.to_dict()

        results = []
        for results_item_data in self.results:
            results_item = results_item_data.to_dict()
            results.append(results_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "volume": volume,
                "policy": policy,
                "results": results,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_backup import ContainerBackup  # noqa: PLC0415
        from ..models.container_backup_policy import ContainerBackupPolicy  # noqa: PLC0415

        d = dict(src_dict)
        volume = d.pop("volume")

        policy = ContainerBackupPolicy.from_dict(d.pop("policy"))

        results = []
        _results = d.pop("results")
        for results_item_data in _results:
            results_item = ContainerBackup.from_dict(results_item_data)

            results.append(results_item)

        list_container_backups_response_200 = cls(
            volume=volume,
            policy=policy,
            results=results,
        )

        list_container_backups_response_200.additional_properties = d
        return list_container_backups_response_200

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
