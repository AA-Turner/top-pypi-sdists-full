from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.open_pay_pal_order_body_rail import OpenPayPalOrderBodyRail
from ..types import UNSET, Unset

T = TypeVar("T", bound="OpenPayPalOrderBody")


@_attrs_define
class OpenPayPalOrderBody:
    """
    Attributes:
        rail (OpenPayPalOrderBodyRail | Unset): `card` for PayPal's Advanced card fields (3-D Secure when required);
            `wallet` (or absent) for the PayPal Buttons. Default: OpenPayPalOrderBodyRail.WALLET.
    """

    rail: OpenPayPalOrderBodyRail | Unset = OpenPayPalOrderBodyRail.WALLET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        rail: str | Unset = UNSET
        if not isinstance(self.rail, Unset):
            rail = self.rail.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if rail is not UNSET:
            field_dict["rail"] = rail

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _rail = d.pop("rail", UNSET)
        rail: OpenPayPalOrderBodyRail | Unset
        if isinstance(_rail, Unset):
            rail = UNSET
        else:
            rail = OpenPayPalOrderBodyRail(_rail)

        open_pay_pal_order_body = cls(
            rail=rail,
        )

        open_pay_pal_order_body.additional_properties = d
        return open_pay_pal_order_body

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
