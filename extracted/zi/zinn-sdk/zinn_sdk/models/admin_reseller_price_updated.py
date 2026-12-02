from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminResellerPriceUpdated")


@_attrs_define
class AdminResellerPriceUpdated:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        plan_code (str):
        interval (str):
        currency (str):
        amount_minor (int):
        is_active (bool):
    """

    id: UUID
    plan_code: str
    interval: str
    currency: str
    amount_minor: int
    is_active: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        plan_code = self.plan_code

        interval = self.interval

        currency = self.currency

        amount_minor = self.amount_minor

        is_active = self.is_active

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "plan_code": plan_code,
                "interval": interval,
                "currency": currency,
                "amount_minor": amount_minor,
                "is_active": is_active,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        plan_code = d.pop("plan_code")

        interval = d.pop("interval")

        currency = d.pop("currency")

        amount_minor = d.pop("amount_minor")

        is_active = d.pop("is_active")

        admin_reseller_price_updated = cls(
            id=id,
            plan_code=plan_code,
            interval=interval,
            currency=currency,
            amount_minor=amount_minor,
            is_active=is_active,
        )

        admin_reseller_price_updated.additional_properties = d
        return admin_reseller_price_updated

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
