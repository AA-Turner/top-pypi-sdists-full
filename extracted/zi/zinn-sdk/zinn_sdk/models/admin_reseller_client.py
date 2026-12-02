from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_reseller_client_status import AdminResellerClientStatus

T = TypeVar("T", bound="AdminResellerClient")


@_attrs_define
class AdminResellerClient:
    """
    Attributes:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        name (str):
        status (AdminResellerClientStatus):
        site_count (int):
        created_at (datetime.datetime):
    """

    org_id: UUID
    name: str
    status: AdminResellerClientStatus
    site_count: int
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        name = self.name

        status = self.status.value

        site_count = self.site_count

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "name": name,
                "status": status,
                "site_count": site_count,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        name = d.pop("name")

        status = AdminResellerClientStatus(d.pop("status"))

        site_count = d.pop("site_count")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        admin_reseller_client = cls(
            org_id=org_id,
            name=name,
            status=status,
            site_count=site_count,
            created_at=created_at,
        )

        admin_reseller_client.additional_properties = d
        return admin_reseller_client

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
