from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ContainerMailMailboxesItem")


@_attrs_define
class ContainerMailMailboxesItem:
    """
    Attributes:
        id (UUID):
        address (str):
        status (str):
        quota_mb (int):
        used_mb (int):
        quota_ceiling_mb (int | Unset): The largest size this mailbox may be set to, a bought 25 or 50 GB size included
            (`0` = no limit).
    """

    id: UUID
    address: str
    status: str
    quota_mb: int
    used_mb: int
    quota_ceiling_mb: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        address = self.address

        status = self.status

        quota_mb = self.quota_mb

        used_mb = self.used_mb

        quota_ceiling_mb = self.quota_ceiling_mb

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "address": address,
                "status": status,
                "quota_mb": quota_mb,
                "used_mb": used_mb,
            }
        )
        if quota_ceiling_mb is not UNSET:
            field_dict["quota_ceiling_mb"] = quota_ceiling_mb

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        address = d.pop("address")

        status = d.pop("status")

        quota_mb = d.pop("quota_mb")

        used_mb = d.pop("used_mb")

        quota_ceiling_mb = d.pop("quota_ceiling_mb", UNSET)

        container_mail_mailboxes_item = cls(
            id=id,
            address=address,
            status=status,
            quota_mb=quota_mb,
            used_mb=used_mb,
            quota_ceiling_mb=quota_ceiling_mb,
        )

        container_mail_mailboxes_item.additional_properties = d
        return container_mail_mailboxes_item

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
