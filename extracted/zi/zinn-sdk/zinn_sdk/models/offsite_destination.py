from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.offsite_destination_kind import OffsiteDestinationKind
from ..models.offsite_destination_status import OffsiteDestinationStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="OffsiteDestination")


@_attrs_define
class OffsiteDestination:
    """A place the customer lets us send backups to. Carries no credential, ever.

    Attributes:
        id (UUID):
        org_id (UUID):
        name (str):
        kind (OffsiteDestinationKind):
        prefix (str):
        status (OffsiteDestinationStatus):
        sites_using (int):
        created_at (datetime.datetime):
        endpoint (str | Unset):
        region (str | Unset):
        bucket (str | Unset):
        host (str | Unset):
        port (int | Unset):
        username (str | Unset):
        host_key_fingerprint (str | Unset): The pinned SFTP host key as `SHA256:…`, the form `ssh-keygen -lf` prints.
        last_checked_at (datetime.datetime | None | Unset):
        last_check_code (str | Unset):
    """

    id: UUID
    org_id: UUID
    name: str
    kind: OffsiteDestinationKind
    prefix: str
    status: OffsiteDestinationStatus
    sites_using: int
    created_at: datetime.datetime
    endpoint: str | Unset = UNSET
    region: str | Unset = UNSET
    bucket: str | Unset = UNSET
    host: str | Unset = UNSET
    port: int | Unset = UNSET
    username: str | Unset = UNSET
    host_key_fingerprint: str | Unset = UNSET
    last_checked_at: datetime.datetime | None | Unset = UNSET
    last_check_code: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        name = self.name

        kind = self.kind.value

        prefix = self.prefix

        status = self.status.value

        sites_using = self.sites_using

        created_at = self.created_at.isoformat()

        endpoint = self.endpoint

        region = self.region

        bucket = self.bucket

        host = self.host

        port = self.port

        username = self.username

        host_key_fingerprint = self.host_key_fingerprint

        last_checked_at: None | str | Unset
        if isinstance(self.last_checked_at, Unset):
            last_checked_at = UNSET
        elif isinstance(self.last_checked_at, datetime.datetime):
            last_checked_at = self.last_checked_at.isoformat()
        else:
            last_checked_at = self.last_checked_at

        last_check_code = self.last_check_code

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "name": name,
                "kind": kind,
                "prefix": prefix,
                "status": status,
                "sites_using": sites_using,
                "created_at": created_at,
            }
        )
        if endpoint is not UNSET:
            field_dict["endpoint"] = endpoint
        if region is not UNSET:
            field_dict["region"] = region
        if bucket is not UNSET:
            field_dict["bucket"] = bucket
        if host is not UNSET:
            field_dict["host"] = host
        if port is not UNSET:
            field_dict["port"] = port
        if username is not UNSET:
            field_dict["username"] = username
        if host_key_fingerprint is not UNSET:
            field_dict["host_key_fingerprint"] = host_key_fingerprint
        if last_checked_at is not UNSET:
            field_dict["last_checked_at"] = last_checked_at
        if last_check_code is not UNSET:
            field_dict["last_check_code"] = last_check_code

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        name = d.pop("name")

        kind = OffsiteDestinationKind(d.pop("kind"))

        prefix = d.pop("prefix")

        status = OffsiteDestinationStatus(d.pop("status"))

        sites_using = d.pop("sites_using")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        endpoint = d.pop("endpoint", UNSET)

        region = d.pop("region", UNSET)

        bucket = d.pop("bucket", UNSET)

        host = d.pop("host", UNSET)

        port = d.pop("port", UNSET)

        username = d.pop("username", UNSET)

        host_key_fingerprint = d.pop("host_key_fingerprint", UNSET)

        def _parse_last_checked_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_checked_at = _parse_last_checked_at(d.pop("last_checked_at", UNSET))

        last_check_code = d.pop("last_check_code", UNSET)

        offsite_destination = cls(
            id=id,
            org_id=org_id,
            name=name,
            kind=kind,
            prefix=prefix,
            status=status,
            sites_using=sites_using,
            created_at=created_at,
            endpoint=endpoint,
            region=region,
            bucket=bucket,
            host=host,
            port=port,
            username=username,
            host_key_fingerprint=host_key_fingerprint,
            last_checked_at=last_checked_at,
            last_check_code=last_check_code,
        )

        offsite_destination.additional_properties = d
        return offsite_destination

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
