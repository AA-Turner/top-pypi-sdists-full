from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.backup_download_preparing_status import BackupDownloadPreparingStatus

T = TypeVar("T", bound="BackupDownloadPreparing")


@_attrs_define
class BackupDownloadPreparing:
    """The complete archive of an incremental backup is being assembled; ask again.

    Attributes:
        status (BackupDownloadPreparingStatus):
        retry_after_seconds (int): Seconds to wait before asking for the grant again.
    """

    status: BackupDownloadPreparingStatus
    retry_after_seconds: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status.value

        retry_after_seconds = self.retry_after_seconds

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
                "retry_after_seconds": retry_after_seconds,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        status = BackupDownloadPreparingStatus(d.pop("status"))

        retry_after_seconds = d.pop("retry_after_seconds")

        backup_download_preparing = cls(
            status=status,
            retry_after_seconds=retry_after_seconds,
        )

        backup_download_preparing.additional_properties = d
        return backup_download_preparing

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
