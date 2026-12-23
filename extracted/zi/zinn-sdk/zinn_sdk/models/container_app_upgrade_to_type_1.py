from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ContainerAppUpgradeToType1")


@_attrs_define
class ContainerAppUpgradeToType1:
    """
    Attributes:
        plan (str):
        memory_mb (int):
        price_minor (int): Monthly price, integer minor units.
        currency (str): ISO 4217 code.
    """

    plan: str
    memory_mb: int
    price_minor: int
    currency: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        plan = self.plan

        memory_mb = self.memory_mb

        price_minor = self.price_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "plan": plan,
                "memory_mb": memory_mb,
                "price_minor": price_minor,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        plan = d.pop("plan")

        memory_mb = d.pop("memory_mb")

        price_minor = d.pop("price_minor")

        currency = d.pop("currency")

        container_app_upgrade_to_type_1 = cls(
            plan=plan,
            memory_mb=memory_mb,
            price_minor=price_minor,
            currency=currency,
        )

        container_app_upgrade_to_type_1.additional_properties = d
        return container_app_upgrade_to_type_1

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
