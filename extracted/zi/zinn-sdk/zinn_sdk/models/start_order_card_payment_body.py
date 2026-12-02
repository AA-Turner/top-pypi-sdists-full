from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="StartOrderCardPaymentBody")


@_attrs_define
class StartOrderCardPaymentBody:
    """
    Attributes:
        save_card (bool | Unset): The customer left "Renew automatically" ticked (it starts ticked). Ignored where the
            market does not let a card renew unattended. Default: False.
    """

    save_card: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        save_card = self.save_card

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if save_card is not UNSET:
            field_dict["save_card"] = save_card

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        save_card = d.pop("save_card", UNSET)

        start_order_card_payment_body = cls(
            save_card=save_card,
        )

        start_order_card_payment_body.additional_properties = d
        return start_order_card_payment_body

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
