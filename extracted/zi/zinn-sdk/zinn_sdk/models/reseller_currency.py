from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ResellerCurrency")


@_attrs_define
class ResellerCurrency:
    """
    Attributes:
        code (str): ISO-4217 alphabetic code.
        name (str):
        symbol (str):
        offered (bool): Whether your clients may be quoted in it. Every currency reads `true` while `offers_all` is set
            — that is the state of a programme that has made no choice, not an empty selection.
    """

    code: str
    name: str
    symbol: str
    offered: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        name = self.name

        symbol = self.symbol

        offered = self.offered

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "name": name,
                "symbol": symbol,
                "offered": offered,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        name = d.pop("name")

        symbol = d.pop("symbol")

        offered = d.pop("offered")

        reseller_currency = cls(
            code=code,
            name=name,
            symbol=symbol,
            offered=offered,
        )

        reseller_currency.additional_properties = d
        return reseller_currency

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
