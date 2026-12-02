from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="TestSettlePartnerOrderResponse200")


@_attrs_define
class TestSettlePartnerOrderResponse200:
    """
    Attributes:
        order_id (UUID):
        human_ref (str):
        status (str):
        total_minor (int):
        currency (str):
    """

    order_id: UUID
    human_ref: str
    status: str
    total_minor: int
    currency: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        order_id = str(self.order_id)

        human_ref = self.human_ref

        status = self.status

        total_minor = self.total_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "order_id": order_id,
                "human_ref": human_ref,
                "status": status,
                "total_minor": total_minor,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        order_id = UUID(d.pop("order_id"))

        human_ref = d.pop("human_ref")

        status = d.pop("status")

        total_minor = d.pop("total_minor")

        currency = d.pop("currency")

        test_settle_partner_order_response_200 = cls(
            order_id=order_id,
            human_ref=human_ref,
            status=status,
            total_minor=total_minor,
            currency=currency,
        )

        test_settle_partner_order_response_200.additional_properties = d
        return test_settle_partner_order_response_200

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
