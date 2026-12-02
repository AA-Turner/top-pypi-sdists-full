from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.admin_customer_created_data_type import AdminCustomerCreatedDataType

T = TypeVar("T", bound="AdminCustomerCreatedData")


@_attrs_define
class AdminCustomerCreatedData:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        name (str):
        type_ (AdminCustomerCreatedDataType):
        parent_org_id (None | str):
        default_currency (str):
        status (str):
        members (int):
    """

    id: UUID
    name: str
    type_: AdminCustomerCreatedDataType
    parent_org_id: None | str
    default_currency: str
    status: str
    members: int

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        type_ = self.type_.value

        parent_org_id: None | str
        parent_org_id = self.parent_org_id

        default_currency = self.default_currency

        status = self.status

        members = self.members

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "name": name,
                "type": type_,
                "parent_org_id": parent_org_id,
                "default_currency": default_currency,
                "status": status,
                "members": members,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        type_ = AdminCustomerCreatedDataType(d.pop("type"))

        def _parse_parent_org_id(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        parent_org_id = _parse_parent_org_id(d.pop("parent_org_id"))

        default_currency = d.pop("default_currency")

        status = d.pop("status")

        members = d.pop("members")

        admin_customer_created_data = cls(
            id=id,
            name=name,
            type_=type_,
            parent_org_id=parent_org_id,
            default_currency=default_currency,
            status=status,
            members=members,
        )

        return admin_customer_created_data
