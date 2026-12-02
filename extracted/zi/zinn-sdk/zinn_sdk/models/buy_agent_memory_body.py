from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="BuyAgentMemoryBody")


@_attrs_define
class BuyAgentMemoryBody:
    """
    Attributes:
        gb (int):
        currency (str | Unset): The currency the customer was quoted in.
        gateway (str | Unset): The payment rail the customer chose.
    """

    gb: int
    currency: str | Unset = UNSET
    gateway: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        gb = self.gb

        currency = self.currency

        gateway = self.gateway

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "gb": gb,
            }
        )
        if currency is not UNSET:
            field_dict["currency"] = currency
        if gateway is not UNSET:
            field_dict["gateway"] = gateway

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        gb = d.pop("gb")

        currency = d.pop("currency", UNSET)

        gateway = d.pop("gateway", UNSET)

        buy_agent_memory_body = cls(
            gb=gb,
            currency=currency,
            gateway=gateway,
        )

        buy_agent_memory_body.additional_properties = d
        return buy_agent_memory_body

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
