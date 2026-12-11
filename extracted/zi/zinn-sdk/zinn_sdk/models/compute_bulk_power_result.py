from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.compute_bulk_power_result_action import ComputeBulkPowerResultAction

if TYPE_CHECKING:
    from ..models.compute_bulk_power_result_refused_item import ComputeBulkPowerResultRefusedItem


T = TypeVar("T", bound="ComputeBulkPowerResult")


@_attrs_define
class ComputeBulkPowerResult:
    """
    Attributes:
        action (ComputeBulkPowerResultAction):
        accepted (list[UUID]): The servers queued for the power change, in the order asked.
        refused (list[ComputeBulkPowerResultRefusedItem]):
    """

    action: ComputeBulkPowerResultAction
    accepted: list[UUID]
    refused: list[ComputeBulkPowerResultRefusedItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        action = self.action.value

        accepted = []
        for accepted_item_data in self.accepted:
            accepted_item = str(accepted_item_data)
            accepted.append(accepted_item)

        refused = []
        for refused_item_data in self.refused:
            refused_item = refused_item_data.to_dict()
            refused.append(refused_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "action": action,
                "accepted": accepted,
                "refused": refused,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_bulk_power_result_refused_item import ComputeBulkPowerResultRefusedItem  # noqa: PLC0415

        d = dict(src_dict)
        action = ComputeBulkPowerResultAction(d.pop("action"))

        accepted = []
        _accepted = d.pop("accepted")
        for accepted_item_data in _accepted:
            accepted_item = UUID(accepted_item_data)

            accepted.append(accepted_item)

        refused = []
        _refused = d.pop("refused")
        for refused_item_data in _refused:
            refused_item = ComputeBulkPowerResultRefusedItem.from_dict(refused_item_data)

            refused.append(refused_item)

        compute_bulk_power_result = cls(
            action=action,
            accepted=accepted,
            refused=refused,
        )

        compute_bulk_power_result.additional_properties = d
        return compute_bulk_power_result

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
