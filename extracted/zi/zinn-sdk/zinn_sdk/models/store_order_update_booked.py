from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.store_order_update_booked_outcome import StoreOrderUpdateBookedOutcome

T = TypeVar("T", bound="StoreOrderUpdateBooked")


@_attrs_define
class StoreOrderUpdateBooked:
    """
    Attributes:
        id (UUID):
        kind (str):
        outcome (StoreOrderUpdateBookedOutcome):
        duplicate (bool): The request_id was seen before; nothing new was booked.
    """

    id: UUID
    kind: str
    outcome: StoreOrderUpdateBookedOutcome
    duplicate: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind

        outcome = self.outcome.value

        duplicate = self.duplicate

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "outcome": outcome,
                "duplicate": duplicate,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = d.pop("kind")

        outcome = StoreOrderUpdateBookedOutcome(d.pop("outcome"))

        duplicate = d.pop("duplicate")

        store_order_update_booked = cls(
            id=id,
            kind=kind,
            outcome=outcome,
            duplicate=duplicate,
        )

        store_order_update_booked.additional_properties = d
        return store_order_update_booked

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
