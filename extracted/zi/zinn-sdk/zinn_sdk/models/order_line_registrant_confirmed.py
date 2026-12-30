from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.order_line_registrant_confirmed_status import OrderLineRegistrantConfirmedStatus

T = TypeVar("T", bound="OrderLineRegistrantConfirmed")


@_attrs_define
class OrderLineRegistrantConfirmed:
    """
    Attributes:
        status (OrderLineRegistrantConfirmedStatus): `retrying`: the transfer is being sent now. `queued`: it is sent at
            the next automatic try.
    """

    status: OrderLineRegistrantConfirmedStatus
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        status = OrderLineRegistrantConfirmedStatus(d.pop("status"))

        order_line_registrant_confirmed = cls(
            status=status,
        )

        order_line_registrant_confirmed.additional_properties = d
        return order_line_registrant_confirmed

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
