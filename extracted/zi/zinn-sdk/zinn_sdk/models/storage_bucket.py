from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.storage_bucket_ownership import StorageBucketOwnership
from ..models.storage_bucket_status import StorageBucketStatus
from ..models.storage_bucket_vendor import StorageBucketVendor
from ..types import UNSET, Unset

T = TypeVar("T", bound="StorageBucket")


@_attrs_define
class StorageBucket:
    """
    Attributes:
        id (UUID):
        name (str): The customer's own label, not the bucket's name at the vendor.
        ownership (StorageBucketOwnership): `zinn` is storage we operate and bill for; `customer` is the organisation's
            own bucket, which costs us nothing and is not metered against their allowance.
        vendor (StorageBucketVendor):
        status (StorageBucketStatus):
        bucket_name (str):
        has_credential (bool): Whether a stored key exists. The key and the Vault path it lives at are deliberately
            absent from this payload.
        metered (bool): Whether this bucket's bytes count against `object_storage_gb`.
        endpoint (str | Unset):
        region (str | Unset):
        public_base_url (str | Unset): Where a public object is readable. Empty means the bucket is private and its
            objects are reachable only through a presigned URL.
        dedicated (bool | Unset): A bucket of the organisation's own, made for its S3 access keys.
        bytes_stored (int | Unset):
        objects_stored (int | Unset):
        usage_measured_at (datetime.datetime | None | Unset): When the size above was last measured against the vendor.
            `null` means it has not been measured yet — which is not the same as empty.
        created_at (datetime.datetime | Unset):
    """

    id: UUID
    name: str
    ownership: StorageBucketOwnership
    vendor: StorageBucketVendor
    status: StorageBucketStatus
    bucket_name: str
    has_credential: bool
    metered: bool
    endpoint: str | Unset = UNSET
    region: str | Unset = UNSET
    public_base_url: str | Unset = UNSET
    dedicated: bool | Unset = UNSET
    bytes_stored: int | Unset = UNSET
    objects_stored: int | Unset = UNSET
    usage_measured_at: datetime.datetime | None | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        ownership = self.ownership.value

        vendor = self.vendor.value

        status = self.status.value

        bucket_name = self.bucket_name

        has_credential = self.has_credential

        metered = self.metered

        endpoint = self.endpoint

        region = self.region

        public_base_url = self.public_base_url

        dedicated = self.dedicated

        bytes_stored = self.bytes_stored

        objects_stored = self.objects_stored

        usage_measured_at: None | str | Unset
        if isinstance(self.usage_measured_at, Unset):
            usage_measured_at = UNSET
        elif isinstance(self.usage_measured_at, datetime.datetime):
            usage_measured_at = self.usage_measured_at.isoformat()
        else:
            usage_measured_at = self.usage_measured_at

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "ownership": ownership,
                "vendor": vendor,
                "status": status,
                "bucket_name": bucket_name,
                "has_credential": has_credential,
                "metered": metered,
            }
        )
        if endpoint is not UNSET:
            field_dict["endpoint"] = endpoint
        if region is not UNSET:
            field_dict["region"] = region
        if public_base_url is not UNSET:
            field_dict["public_base_url"] = public_base_url
        if dedicated is not UNSET:
            field_dict["dedicated"] = dedicated
        if bytes_stored is not UNSET:
            field_dict["bytes_stored"] = bytes_stored
        if objects_stored is not UNSET:
            field_dict["objects_stored"] = objects_stored
        if usage_measured_at is not UNSET:
            field_dict["usage_measured_at"] = usage_measured_at
        if created_at is not UNSET:
            field_dict["created_at"] = created_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        ownership = StorageBucketOwnership(d.pop("ownership"))

        vendor = StorageBucketVendor(d.pop("vendor"))

        status = StorageBucketStatus(d.pop("status"))

        bucket_name = d.pop("bucket_name")

        has_credential = d.pop("has_credential")

        metered = d.pop("metered")

        endpoint = d.pop("endpoint", UNSET)

        region = d.pop("region", UNSET)

        public_base_url = d.pop("public_base_url", UNSET)

        dedicated = d.pop("dedicated", UNSET)

        bytes_stored = d.pop("bytes_stored", UNSET)

        objects_stored = d.pop("objects_stored", UNSET)

        def _parse_usage_measured_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                usage_measured_at_type_0 = datetime.datetime.fromisoformat(data)

                return usage_measured_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        usage_measured_at = _parse_usage_measured_at(d.pop("usage_measured_at", UNSET))

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        storage_bucket = cls(
            id=id,
            name=name,
            ownership=ownership,
            vendor=vendor,
            status=status,
            bucket_name=bucket_name,
            has_credential=has_credential,
            metered=metered,
            endpoint=endpoint,
            region=region,
            public_base_url=public_base_url,
            dedicated=dedicated,
            bytes_stored=bytes_stored,
            objects_stored=objects_stored,
            usage_measured_at=usage_measured_at,
            created_at=created_at,
        )

        storage_bucket.additional_properties = d
        return storage_bucket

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
