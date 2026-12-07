from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="QuoteEmailMarketingMessageResponse200")


@_attrs_define
class QuoteEmailMarketingMessageResponse200:
    """
    Attributes:
        country (str): ISO 3166-1 alpha-2 country of the contact's number.
        parts (int): The SMS parts the text needs.
        price_usd_micros (int): What the send would debit, in US dollar micros (1/1,000,000 USD).
    """

    country: str
    parts: int
    price_usd_micros: int

    def to_dict(self) -> dict[str, Any]:
        country = self.country

        parts = self.parts

        price_usd_micros = self.price_usd_micros

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "country": country,
                "parts": parts,
                "price_usd_micros": price_usd_micros,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        country = d.pop("country")

        parts = d.pop("parts")

        price_usd_micros = d.pop("price_usd_micros")

        quote_email_marketing_message_response_200 = cls(
            country=country,
            parts=parts,
            price_usd_micros=price_usd_micros,
        )

        return quote_email_marketing_message_response_200
