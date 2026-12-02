from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ConnectorBackupJob")


@_attrs_define
class ConnectorBackupJob:
    """A backup for the connector plugin to run, or an empty object when nothing is due. Both `job_id` and `upload_url` are
    present together or not at all.

        Attributes:
            job_id (UUID | Unset): The backup row this upload settles.
            upload_url (str | Unset): A short-lived presigned PUT. ⛔ A bearer credential — whoever holds it can write that
                object — so the plugin never logs it, stores it, or shows it in an admin notice. It grants exactly one derived
                object key and nothing else.
    """

    job_id: UUID | Unset = UNSET
    upload_url: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        job_id: str | Unset = UNSET
        if not isinstance(self.job_id, Unset):
            job_id = str(self.job_id)

        upload_url = self.upload_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if job_id is not UNSET:
            field_dict["job_id"] = job_id
        if upload_url is not UNSET:
            field_dict["upload_url"] = upload_url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _job_id = d.pop("job_id", UNSET)
        job_id: UUID | Unset
        if isinstance(_job_id, Unset):
            job_id = UNSET
        else:
            job_id = UUID(_job_id)

        upload_url = d.pop("upload_url", UNSET)

        connector_backup_job = cls(
            job_id=job_id,
            upload_url=upload_url,
        )

        connector_backup_job.additional_properties = d
        return connector_backup_job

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
