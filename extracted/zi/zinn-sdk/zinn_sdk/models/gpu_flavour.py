from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="GpuFlavour")


@_attrs_define
class GpuFlavour:
    """
    Attributes:
        id (str):
        name (str):
        gpu_count (int | Unset):
        gpu_model (str | Unset):
        vcpus (int | Unset):
        ram_gb (int | Unset):
        price_per_hour_minor (int | None | Unset): Minor units of `currency` per GPU-hour. ⛔⛔ **`null` today for every
            row, and that is correct rather than missing** — the provider's flavour catalogue carries no price, and quoting
            one from a public rate card would be a list price for a different account presented as a measured one. Clients
            must render "price on request" and must **not** draw a zero.
        currency (str | Unset): ISO 4217 code the price would be denominated in.
    """

    id: str
    name: str
    gpu_count: int | Unset = UNSET
    gpu_model: str | Unset = UNSET
    vcpus: int | Unset = UNSET
    ram_gb: int | Unset = UNSET
    price_per_hour_minor: int | None | Unset = UNSET
    currency: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        name = self.name

        gpu_count = self.gpu_count

        gpu_model = self.gpu_model

        vcpus = self.vcpus

        ram_gb = self.ram_gb

        price_per_hour_minor: int | None | Unset
        if isinstance(self.price_per_hour_minor, Unset):
            price_per_hour_minor = UNSET
        else:
            price_per_hour_minor = self.price_per_hour_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
            }
        )
        if gpu_count is not UNSET:
            field_dict["gpu_count"] = gpu_count
        if gpu_model is not UNSET:
            field_dict["gpu_model"] = gpu_model
        if vcpus is not UNSET:
            field_dict["vcpus"] = vcpus
        if ram_gb is not UNSET:
            field_dict["ram_gb"] = ram_gb
        if price_per_hour_minor is not UNSET:
            field_dict["price_per_hour_minor"] = price_per_hour_minor
        if currency is not UNSET:
            field_dict["currency"] = currency

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        name = d.pop("name")

        gpu_count = d.pop("gpu_count", UNSET)

        gpu_model = d.pop("gpu_model", UNSET)

        vcpus = d.pop("vcpus", UNSET)

        ram_gb = d.pop("ram_gb", UNSET)

        def _parse_price_per_hour_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        price_per_hour_minor = _parse_price_per_hour_minor(d.pop("price_per_hour_minor", UNSET))

        currency = d.pop("currency", UNSET)

        gpu_flavour = cls(
            id=id,
            name=name,
            gpu_count=gpu_count,
            gpu_model=gpu_model,
            vcpus=vcpus,
            ram_gb=ram_gb,
            price_per_hour_minor=price_per_hour_minor,
            currency=currency,
        )

        gpu_flavour.additional_properties = d
        return gpu_flavour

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
