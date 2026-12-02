from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.cart_line_create_aged_destination_kind import CartLineCreateAgedDestinationKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="CartLineCreateAgedDestination")


@_attrs_define
class CartLineCreateAgedDestination:
    """Where the bought aged domain goes, asked in the checkout so staff never have to ask: `registrar` (pushed to your own
    account there — `registrar` and `account` required) or `zinn` (registered with us in your name).

        Attributes:
            kind (CartLineCreateAgedDestinationKind):
            registrar (str | Unset):
            account (str | Unset):
    """

    kind: CartLineCreateAgedDestinationKind
    registrar: str | Unset = UNSET
    account: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        registrar = self.registrar

        account = self.account

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
            }
        )
        if registrar is not UNSET:
            field_dict["registrar"] = registrar
        if account is not UNSET:
            field_dict["account"] = account

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = CartLineCreateAgedDestinationKind(d.pop("kind"))

        registrar = d.pop("registrar", UNSET)

        account = d.pop("account", UNSET)

        cart_line_create_aged_destination = cls(
            kind=kind,
            registrar=registrar,
            account=account,
        )

        cart_line_create_aged_destination.additional_properties = d
        return cart_line_create_aged_destination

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
