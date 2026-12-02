from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.storage_bucket_write_ownership import StorageBucketWriteOwnership
from ..models.storage_bucket_write_vendor import StorageBucketWriteVendor
from ..types import UNSET, Unset

T = TypeVar("T", bound="StorageBucketWrite")


@_attrs_define
class StorageBucketWrite:
    """
    Attributes:
        name (str):
        ownership (StorageBucketWriteOwnership | Unset):  Default: StorageBucketWriteOwnership.ZINN.
        vendor (StorageBucketWriteVendor | Unset):
        bucket_name (str | Unset):
        endpoint (str | Unset):
        region (str | Unset):
        public_base_url (str | Unset):
        access_key_id (str | Unset): Required for `ownership: customer`. Written to Vault, never to a column.
        secret_access_key (str | Unset): Required for `ownership: customer`. Written to Vault, never to a column.
    """

    name: str
    ownership: StorageBucketWriteOwnership | Unset = StorageBucketWriteOwnership.ZINN
    vendor: StorageBucketWriteVendor | Unset = UNSET
    bucket_name: str | Unset = UNSET
    endpoint: str | Unset = UNSET
    region: str | Unset = UNSET
    public_base_url: str | Unset = UNSET
    access_key_id: str | Unset = UNSET
    secret_access_key: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        ownership: str | Unset = UNSET
        if not isinstance(self.ownership, Unset):
            ownership = self.ownership.value

        vendor: str | Unset = UNSET
        if not isinstance(self.vendor, Unset):
            vendor = self.vendor.value

        bucket_name = self.bucket_name

        endpoint = self.endpoint

        region = self.region

        public_base_url = self.public_base_url

        access_key_id = self.access_key_id

        secret_access_key = self.secret_access_key

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
            }
        )
        if ownership is not UNSET:
            field_dict["ownership"] = ownership
        if vendor is not UNSET:
            field_dict["vendor"] = vendor
        if bucket_name is not UNSET:
            field_dict["bucket_name"] = bucket_name
        if endpoint is not UNSET:
            field_dict["endpoint"] = endpoint
        if region is not UNSET:
            field_dict["region"] = region
        if public_base_url is not UNSET:
            field_dict["public_base_url"] = public_base_url
        if access_key_id is not UNSET:
            field_dict["access_key_id"] = access_key_id
        if secret_access_key is not UNSET:
            field_dict["secret_access_key"] = secret_access_key

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        _ownership = d.pop("ownership", UNSET)
        ownership: StorageBucketWriteOwnership | Unset
        if isinstance(_ownership, Unset):
            ownership = UNSET
        else:
            ownership = StorageBucketWriteOwnership(_ownership)

        _vendor = d.pop("vendor", UNSET)
        vendor: StorageBucketWriteVendor | Unset
        if isinstance(_vendor, Unset):
            vendor = UNSET
        else:
            vendor = StorageBucketWriteVendor(_vendor)

        bucket_name = d.pop("bucket_name", UNSET)

        endpoint = d.pop("endpoint", UNSET)

        region = d.pop("region", UNSET)

        public_base_url = d.pop("public_base_url", UNSET)

        access_key_id = d.pop("access_key_id", UNSET)

        secret_access_key = d.pop("secret_access_key", UNSET)

        storage_bucket_write = cls(
            name=name,
            ownership=ownership,
            vendor=vendor,
            bucket_name=bucket_name,
            endpoint=endpoint,
            region=region,
            public_base_url=public_base_url,
            access_key_id=access_key_id,
            secret_access_key=secret_access_key,
        )

        storage_bucket_write.additional_properties = d
        return storage_bucket_write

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
