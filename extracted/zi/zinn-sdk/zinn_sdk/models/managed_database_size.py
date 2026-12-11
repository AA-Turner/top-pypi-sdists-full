from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ManagedDatabaseSize")


@_attrs_define
class ManagedDatabaseSize:
    """
    Attributes:
        code (str):
        name (str):
        vcpu (int):
        ram_gb (int):
        storage_gb (int):
        high_availability (bool):
        price_minor (int): Monthly price in integer minor units (§2.8 — money is never a float): what the basket charges
            in `currency`.
        currency (str):  Example: EUR.
        memory_mb (int | Unset): Memory in MB. Exact for Zinn® Managed Redis (Valkey) plans, whose smallest size is 256
            MB (`ram_gb` rounds it up to 1); `ram_gb * 1024` for the SQL engines.
    """

    code: str
    name: str
    vcpu: int
    ram_gb: int
    storage_gb: int
    high_availability: bool
    price_minor: int
    currency: str
    memory_mb: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        name = self.name

        vcpu = self.vcpu

        ram_gb = self.ram_gb

        storage_gb = self.storage_gb

        high_availability = self.high_availability

        price_minor = self.price_minor

        currency = self.currency

        memory_mb = self.memory_mb

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "name": name,
                "vcpu": vcpu,
                "ram_gb": ram_gb,
                "storage_gb": storage_gb,
                "high_availability": high_availability,
                "price_minor": price_minor,
                "currency": currency,
            }
        )
        if memory_mb is not UNSET:
            field_dict["memory_mb"] = memory_mb

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        name = d.pop("name")

        vcpu = d.pop("vcpu")

        ram_gb = d.pop("ram_gb")

        storage_gb = d.pop("storage_gb")

        high_availability = d.pop("high_availability")

        price_minor = d.pop("price_minor")

        currency = d.pop("currency")

        memory_mb = d.pop("memory_mb", UNSET)

        managed_database_size = cls(
            code=code,
            name=name,
            vcpu=vcpu,
            ram_gb=ram_gb,
            storage_gb=storage_gb,
            high_availability=high_availability,
            price_minor=price_minor,
            currency=currency,
            memory_mb=memory_mb,
        )

        managed_database_size.additional_properties = d
        return managed_database_size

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
