from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.offsite_destination_write_kind import OffsiteDestinationWriteKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="OffsiteDestinationWrite")


@_attrs_define
class OffsiteDestinationWrite:
    """
    Attributes:
        name (str):
        kind (OffsiteDestinationWriteKind):
        org_id (UUID | Unset):
        prefix (str | Unset):
        endpoint (str | Unset): S3: an https:// endpoint with no path.
        region (str | Unset): S3: the bucket's region, or auto for Cloudflare R2.
        bucket (str | Unset):
        access_key_id (str | Unset):
        secret_access_key (str | Unset):
        host (str | Unset): SFTP: the server's host name.
        port (int | Unset):
        username (str | Unset):
        password (str | Unset):
        private_key (str | Unset): OpenSSH format.
    """

    name: str
    kind: OffsiteDestinationWriteKind
    org_id: UUID | Unset = UNSET
    prefix: str | Unset = UNSET
    endpoint: str | Unset = UNSET
    region: str | Unset = UNSET
    bucket: str | Unset = UNSET
    access_key_id: str | Unset = UNSET
    secret_access_key: str | Unset = UNSET
    host: str | Unset = UNSET
    port: int | Unset = UNSET
    username: str | Unset = UNSET
    password: str | Unset = UNSET
    private_key: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        kind = self.kind.value

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        prefix = self.prefix

        endpoint = self.endpoint

        region = self.region

        bucket = self.bucket

        access_key_id = self.access_key_id

        secret_access_key = self.secret_access_key

        host = self.host

        port = self.port

        username = self.username

        password = self.password

        private_key = self.private_key

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "kind": kind,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if prefix is not UNSET:
            field_dict["prefix"] = prefix
        if endpoint is not UNSET:
            field_dict["endpoint"] = endpoint
        if region is not UNSET:
            field_dict["region"] = region
        if bucket is not UNSET:
            field_dict["bucket"] = bucket
        if access_key_id is not UNSET:
            field_dict["access_key_id"] = access_key_id
        if secret_access_key is not UNSET:
            field_dict["secret_access_key"] = secret_access_key
        if host is not UNSET:
            field_dict["host"] = host
        if port is not UNSET:
            field_dict["port"] = port
        if username is not UNSET:
            field_dict["username"] = username
        if password is not UNSET:
            field_dict["password"] = password
        if private_key is not UNSET:
            field_dict["private_key"] = private_key

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        kind = OffsiteDestinationWriteKind(d.pop("kind"))

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        prefix = d.pop("prefix", UNSET)

        endpoint = d.pop("endpoint", UNSET)

        region = d.pop("region", UNSET)

        bucket = d.pop("bucket", UNSET)

        access_key_id = d.pop("access_key_id", UNSET)

        secret_access_key = d.pop("secret_access_key", UNSET)

        host = d.pop("host", UNSET)

        port = d.pop("port", UNSET)

        username = d.pop("username", UNSET)

        password = d.pop("password", UNSET)

        private_key = d.pop("private_key", UNSET)

        offsite_destination_write = cls(
            name=name,
            kind=kind,
            org_id=org_id,
            prefix=prefix,
            endpoint=endpoint,
            region=region,
            bucket=bucket,
            access_key_id=access_key_id,
            secret_access_key=secret_access_key,
            host=host,
            port=port,
            username=username,
            password=password,
            private_key=private_key,
        )

        offsite_destination_write.additional_properties = d
        return offsite_destination_write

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
