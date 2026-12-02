from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.compute_add_on_ledger_row import ComputeAddOnLedgerRow


T = TypeVar("T", bound="ListAdminComputeAddOnsResponse200")


@_attrs_define
class ListAdminComputeAddOnsResponse200:
    """
    Attributes:
        active_scope (str): How `active` was counted, so a zero can always be attributed.
        data (list[ComputeAddOnLedgerRow]):
    """

    active_scope: str
    data: list[ComputeAddOnLedgerRow]

    def to_dict(self) -> dict[str, Any]:
        active_scope = self.active_scope

        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "active_scope": active_scope,
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_add_on_ledger_row import ComputeAddOnLedgerRow  # noqa: PLC0415

        d = dict(src_dict)
        active_scope = d.pop("active_scope")

        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = ComputeAddOnLedgerRow.from_dict(data_item_data)

            data.append(data_item)

        list_admin_compute_add_ons_response_200 = cls(
            active_scope=active_scope,
            data=data,
        )

        return list_admin_compute_add_ons_response_200
