from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ConnectedServerQuote")


@_attrs_define
class ConnectedServerQuote:
    """
    Attributes:
        free (bool):
        amount_minor (int):
        currency (str):
    """

    free: bool
    amount_minor: int
    currency: str

    def to_dict(self) -> dict[str, Any]:
        free = self.free

        amount_minor = self.amount_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "free": free,
                "amount_minor": amount_minor,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        free = d.pop("free")

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        connected_server_quote = cls(
            free=free,
            amount_minor=amount_minor,
            currency=currency,
        )

        return connected_server_quote
