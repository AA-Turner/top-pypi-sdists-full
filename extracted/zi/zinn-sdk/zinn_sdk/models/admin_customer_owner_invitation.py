from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.admin_customer_owner_invitation_data import AdminCustomerOwnerInvitationData


T = TypeVar("T", bound="AdminCustomerOwnerInvitation")


@_attrs_define
class AdminCustomerOwnerInvitation:
    """
    Attributes:
        data (AdminCustomerOwnerInvitationData):
    """

    data: AdminCustomerOwnerInvitationData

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
        from ..models.admin_customer_owner_invitation_data import AdminCustomerOwnerInvitationData  # noqa: PLC0415

        d = dict(src_dict)
        data = AdminCustomerOwnerInvitationData.from_dict(d.pop("data"))

        admin_customer_owner_invitation = cls(
            data=data,
        )

        return admin_customer_owner_invitation
