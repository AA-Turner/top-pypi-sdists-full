from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.deployable_plan import DeployablePlan


T = TypeVar("T", bound="GetAdminCustomerSlotsResponse200")


@_attrs_define
class GetAdminCustomerSlotsResponse200:
    """
    Attributes:
        org_id (UUID):
        org_name (str):
        data (list[DeployablePlan]):
    """

    org_id: UUID
    org_name: str
    data: list[DeployablePlan]

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        org_name = self.org_name

        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "org_id": org_id,
                "org_name": org_name,
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.deployable_plan import DeployablePlan  # noqa: PLC0415

        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        org_name = d.pop("org_name")

        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = DeployablePlan.from_dict(data_item_data)

            data.append(data_item)

        get_admin_customer_slots_response_200 = cls(
            org_id=org_id,
            org_name=org_name,
            data=data,
        )

        return get_admin_customer_slots_response_200
