from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="RegistrarTransferSavings")


@_attrs_define
class RegistrarTransferSavings:
    """What a year costs at the current registrar against on this platform. ⛔ `their_renewal_minor` is a PUBLISHED price
    (only Porkbun publishes one) and is `null` otherwise — the client says "your registrar does not publish its renewal
    price", never a guess.

        Attributes:
            currency (str):
            published (bool): Whether the current registrar's published price list was read.
            their_renewal_minor (int | None):
            our_renewal_minor (int | None):
    """

    currency: str
    published: bool
    their_renewal_minor: int | None
    our_renewal_minor: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency

        published = self.published

        their_renewal_minor: int | None
        their_renewal_minor = self.their_renewal_minor

        our_renewal_minor: int | None
        our_renewal_minor = self.our_renewal_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "currency": currency,
                "published": published,
                "their_renewal_minor": their_renewal_minor,
                "our_renewal_minor": our_renewal_minor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        currency = d.pop("currency")

        published = d.pop("published")

        def _parse_their_renewal_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        their_renewal_minor = _parse_their_renewal_minor(d.pop("their_renewal_minor"))

        def _parse_our_renewal_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        our_renewal_minor = _parse_our_renewal_minor(d.pop("our_renewal_minor"))

        registrar_transfer_savings = cls(
            currency=currency,
            published=published,
            their_renewal_minor=their_renewal_minor,
            our_renewal_minor=our_renewal_minor,
        )

        registrar_transfer_savings.additional_properties = d
        return registrar_transfer_savings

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
