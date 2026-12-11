from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.compute_bulk_power_result_refused_item_code import ComputeBulkPowerResultRefusedItemCode

T = TypeVar("T", bound="ComputeBulkPowerResultRefusedItem")


@_attrs_define
class ComputeBulkPowerResultRefusedItem:
    """
    Attributes:
        server_id (UUID):
        code (ComputeBulkPowerResultRefusedItemCode):
        message (str): Why, in the customer's words (the single power button's refusal).
    """

    server_id: UUID
    code: ComputeBulkPowerResultRefusedItemCode
    message: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        server_id = str(self.server_id)

        code = self.code.value

        message = self.message

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "server_id": server_id,
                "code": code,
                "message": message,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        server_id = UUID(d.pop("server_id"))

        code = ComputeBulkPowerResultRefusedItemCode(d.pop("code"))

        message = d.pop("message")

        compute_bulk_power_result_refused_item = cls(
            server_id=server_id,
            code=code,
            message=message,
        )

        compute_bulk_power_result_refused_item.additional_properties = d
        return compute_bulk_power_result_refused_item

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
