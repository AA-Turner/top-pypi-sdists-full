from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ContainerAppListPlansItem")


@_attrs_define
class ContainerAppListPlansItem:
    """
    Attributes:
        code (str):
        memory_mb (int):
        cpu_millis (int):
        disk_gb (int):
        price_minor (int): Monthly price in minor units.
        currency (str):
        available (int): Paid subscriptions of this plan with no app on them yet.
    """

    code: str
    memory_mb: int
    cpu_millis: int
    disk_gb: int
    price_minor: int
    currency: str
    available: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        memory_mb = self.memory_mb

        cpu_millis = self.cpu_millis

        disk_gb = self.disk_gb

        price_minor = self.price_minor

        currency = self.currency

        available = self.available

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "memory_mb": memory_mb,
                "cpu_millis": cpu_millis,
                "disk_gb": disk_gb,
                "price_minor": price_minor,
                "currency": currency,
                "available": available,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        memory_mb = d.pop("memory_mb")

        cpu_millis = d.pop("cpu_millis")

        disk_gb = d.pop("disk_gb")

        price_minor = d.pop("price_minor")

        currency = d.pop("currency")

        available = d.pop("available")

        container_app_list_plans_item = cls(
            code=code,
            memory_mb=memory_mb,
            cpu_millis=cpu_millis,
            disk_gb=disk_gb,
            price_minor=price_minor,
            currency=currency,
            available=available,
        )

        container_app_list_plans_item.additional_properties = d
        return container_app_list_plans_item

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
