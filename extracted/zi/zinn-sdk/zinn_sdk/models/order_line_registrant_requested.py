from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.order_line_registrant_requested_status import OrderLineRegistrantRequestedStatus

T = TypeVar("T", bound="OrderLineRegistrantRequested")


@_attrs_define
class OrderLineRegistrantRequested:
    """
    Attributes:
        status (OrderLineRegistrantRequestedStatus):
        sent_to (str): The masked address the link went to, e.g. `a***@example.com`.
        expires_in_hours (int):
    """

    status: OrderLineRegistrantRequestedStatus
    sent_to: str
    expires_in_hours: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status.value

        sent_to = self.sent_to

        expires_in_hours = self.expires_in_hours

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
                "sent_to": sent_to,
                "expires_in_hours": expires_in_hours,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        status = OrderLineRegistrantRequestedStatus(d.pop("status"))

        sent_to = d.pop("sent_to")

        expires_in_hours = d.pop("expires_in_hours")

        order_line_registrant_requested = cls(
            status=status,
            sent_to=sent_to,
            expires_in_hours=expires_in_hours,
        )

        order_line_registrant_requested.additional_properties = d
        return order_line_registrant_requested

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
