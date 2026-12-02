from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="FleetWorkerSize")


@_attrs_define
class FleetWorkerSize:
    """One box size an operator may choose, priced and stocked for one location.

    Attributes:
        name (str):  Example: cx33.
        cores (int):  Example: 4.
        memory_gb (int):  Example: 8.
        disk_gb (int):  Example: 80.
        cpu_type (str):  Example: shared.
        monthly_price (float): Gross price per month at that location, in `currency`, read live. Never cached — a stored
            price is a claim that ages silently. Example: 9.99.
        currency (str): The provider account's billing currency (ISO 4217), read from the provider. The Hetzner account
            bills in USD. Example: USD.
        available (bool): Whether the location can create one RIGHT NOW. ⛔ Not decoration: a priced, out-of-stock size
            looks identical to a buyable one, and choosing it fails at `terraform apply` after a licence seat has been
            consumed. Stock moves within minutes — on the day this shipped, `hel1` stopped offering `cx43` between two reads
            in one session.
    """

    name: str
    cores: int
    memory_gb: int
    disk_gb: int
    cpu_type: str
    monthly_price: float
    currency: str
    available: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        cores = self.cores

        memory_gb = self.memory_gb

        disk_gb = self.disk_gb

        cpu_type = self.cpu_type

        monthly_price = self.monthly_price

        currency = self.currency

        available = self.available

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "cores": cores,
                "memory_gb": memory_gb,
                "disk_gb": disk_gb,
                "cpu_type": cpu_type,
                "monthly_price": monthly_price,
                "currency": currency,
                "available": available,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        cores = d.pop("cores")

        memory_gb = d.pop("memory_gb")

        disk_gb = d.pop("disk_gb")

        cpu_type = d.pop("cpu_type")

        monthly_price = d.pop("monthly_price")

        currency = d.pop("currency")

        available = d.pop("available")

        fleet_worker_size = cls(
            name=name,
            cores=cores,
            memory_gb=memory_gb,
            disk_gb=disk_gb,
            cpu_type=cpu_type,
            monthly_price=monthly_price,
            currency=currency,
            available=available,
        )

        fleet_worker_size.additional_properties = d
        return fleet_worker_size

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
