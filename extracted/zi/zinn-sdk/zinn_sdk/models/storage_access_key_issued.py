from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="StorageAccessKeyIssued")


@_attrs_define
class StorageAccessKeyIssued:
    """
    Attributes:
        id (UUID):
        label (str):
        access_key_id (str): The S3 access key id.
        bucket_name (str):
        endpoint (str): The S3 endpoint for this bucket.
        created_at (datetime.datetime):
        secret_access_key (str): Shown once, here. It is stored nowhere and cannot be shown again.
        region (str | Unset):
        rotated_at (datetime.datetime | None | Unset):
    """

    id: UUID
    label: str
    access_key_id: str
    bucket_name: str
    endpoint: str
    created_at: datetime.datetime
    secret_access_key: str
    region: str | Unset = UNSET
    rotated_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        label = self.label

        access_key_id = self.access_key_id

        bucket_name = self.bucket_name

        endpoint = self.endpoint

        created_at = self.created_at.isoformat()

        secret_access_key = self.secret_access_key

        region = self.region

        rotated_at: None | str | Unset
        if isinstance(self.rotated_at, Unset):
            rotated_at = UNSET
        elif isinstance(self.rotated_at, datetime.datetime):
            rotated_at = self.rotated_at.isoformat()
        else:
            rotated_at = self.rotated_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "label": label,
                "access_key_id": access_key_id,
                "bucket_name": bucket_name,
                "endpoint": endpoint,
                "created_at": created_at,
                "secret_access_key": secret_access_key,
            }
        )
        if region is not UNSET:
            field_dict["region"] = region
        if rotated_at is not UNSET:
            field_dict["rotated_at"] = rotated_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        label = d.pop("label")

        access_key_id = d.pop("access_key_id")

        bucket_name = d.pop("bucket_name")

        endpoint = d.pop("endpoint")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        secret_access_key = d.pop("secret_access_key")

        region = d.pop("region", UNSET)

        def _parse_rotated_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                rotated_at_type_0 = datetime.datetime.fromisoformat(data)

                return rotated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        rotated_at = _parse_rotated_at(d.pop("rotated_at", UNSET))

        storage_access_key_issued = cls(
            id=id,
            label=label,
            access_key_id=access_key_id,
            bucket_name=bucket_name,
            endpoint=endpoint,
            created_at=created_at,
            secret_access_key=secret_access_key,
            region=region,
            rotated_at=rotated_at,
        )

        storage_access_key_issued.additional_properties = d
        return storage_access_key_issued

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
