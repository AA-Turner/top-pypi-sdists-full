from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="RefundAdminHeldOrderLineResponse200")


@_attrs_define
class RefundAdminHeldOrderLineResponse200:
    """
    Attributes:
        line_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        refunded_minor (int): Credit issued
        currency (str): ISO 4217 code of the credit.
    """

    line_id: UUID
    refunded_minor: int
    currency: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        line_id = str(self.line_id)

        refunded_minor = self.refunded_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "line_id": line_id,
                "refunded_minor": refunded_minor,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        line_id = UUID(d.pop("line_id"))

        refunded_minor = d.pop("refunded_minor")

        currency = d.pop("currency")

        refund_admin_held_order_line_response_200 = cls(
            line_id=line_id,
            refunded_minor=refunded_minor,
            currency=currency,
        )

        refund_admin_held_order_line_response_200.additional_properties = d
        return refund_admin_held_order_line_response_200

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
