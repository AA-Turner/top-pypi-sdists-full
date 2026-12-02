from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.admin_customer_created_data import AdminCustomerCreatedData


T = TypeVar("T", bound="AdminCustomerCreated")


@_attrs_define
class AdminCustomerCreated:
    """
    Attributes:
        data (AdminCustomerCreatedData):
    """

    data: AdminCustomerCreatedData

    def to_dict(self) -> dict[str, Any]:
        data = self.data.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_customer_created_data import AdminCustomerCreatedData  # noqa: PLC0415

        d = dict(src_dict)
        data = AdminCustomerCreatedData.from_dict(d.pop("data"))

        admin_customer_created = cls(
            data=data,
        )

        return admin_customer_created
