from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.cart_line_create_aged_destination_kind import CartLineCreateAgedDestinationKind

T = TypeVar("T", bound="CartLineCreateAgedDestination")


@_attrs_define
class CartLineCreateAgedDestination:
    """Where the bought aged domain goes, asked in the checkout so staff never have to ask: `zinn` (moved into your Zinn®
    account automatically with the transfer code; the default; the basket adds an `aged_domain_transfer` fee line at our
    standard transfer-in price for the TLD, which includes a year's renewal) or `code` (the transfer code is sent to
    you; no fee). A TLD with no transfer price is switched to `code` on the next basket read and its line metadata
    carries `code_only: true`. AGEDORDER r6 (owner 2026-12-14): `registrar` (your own registrar account) is refused with
    a 422. IDDOMAINS (owner 2026-12-16): a `.id` name (incl. `.co.id`, `.my.id`, ...) is always `managed` — we hold it
    for you in our managed account, it shows in your My domains with its DNS, nameservers are changed on request and we
    renew it (auto-renew on). Any other kind sent for a `.id` name is switched to `managed` on the next basket read
    (line metadata `managed_only: true`); `managed` for a non-`.id` name is a 422.

        Attributes:
            kind (CartLineCreateAgedDestinationKind):
    """

    kind: CartLineCreateAgedDestinationKind
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = CartLineCreateAgedDestinationKind(d.pop("kind"))

        cart_line_create_aged_destination = cls(
            kind=kind,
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
