from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ResellerVendorServiceDraw")


@_attrs_define
class ResellerVendorServiceDraw:
    """
    Attributes:
        service (str): The upstream vendor, e.g. `dataforseo`, `majestic`, `llm`.
        calls (int): Billed calls made for your client base in the period. Always known.
        cost_micros (int | None): What those calls cost, USD micros. `null` when this vendor bills in prepaid units we
            do not price per call — it is **not** zero, and must never be shown as free.
        is_priced (bool): `false` means `cost_micros` is `null` and these calls are excluded from every money total in
            this response.
    """

    service: str
    calls: int
    cost_micros: int | None
    is_priced: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        service = self.service

        calls = self.calls

        cost_micros: int | None
        cost_micros = self.cost_micros

        is_priced = self.is_priced

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "service": service,
                "calls": calls,
                "cost_micros": cost_micros,
                "is_priced": is_priced,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        service = d.pop("service")

        calls = d.pop("calls")

        def _parse_cost_micros(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        cost_micros = _parse_cost_micros(d.pop("cost_micros"))

        is_priced = d.pop("is_priced")

        reseller_vendor_service_draw = cls(
            service=service,
            calls=calls,
            cost_micros=cost_micros,
            is_priced=is_priced,
        )

        reseller_vendor_service_draw.additional_properties = d
        return reseller_vendor_service_draw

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
