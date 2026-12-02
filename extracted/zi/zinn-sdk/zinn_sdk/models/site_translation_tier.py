from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteTranslationTier")


@_attrs_define
class SiteTranslationTier:
    """One purchasable allowance. Every tier includes every language.

    Attributes:
        code (str):  Example: site_translation_standard.
        label (str):  Example: Standard site.
        max_words (int): Fair-use ceiling on translatable words across the whole site.
        price_minor (int): Monthly price in minor units of `currency` (§2.8 — never a float), converted server-side for
            the caller.
        currency (str): The currency `price_minor` is in — **the caller's**, not the stored USD. ⛔ This field returned a
            hardcoded `USD` until D19222, while `GET /v1/extras` quoted the same three products converted, so one console
            showed one product at two prices in two currencies (measured on production: `$19.00` on the site's Translation
            tab against `IDR 1,042,000 / mo` on the storefront). Both endpoints now price through the same
            `extras.service.quoted_price` the purchase captures, so what is shown is what is billed. A currency with no
            stored FX rate reports `USD` rather than labelling an unconverted number with the requested symbol. Example:
            USD.
    """

    code: str
    label: str
    max_words: int
    price_minor: int
    currency: str

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        label = self.label

        max_words = self.max_words

        price_minor = self.price_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "code": code,
                "label": label,
                "max_words": max_words,
                "price_minor": price_minor,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        label = d.pop("label")

        max_words = d.pop("max_words")

        price_minor = d.pop("price_minor")

        currency = d.pop("currency")

        site_translation_tier = cls(
            code=code,
            label=label,
            max_words=max_words,
            price_minor=price_minor,
            currency=currency,
        )

        return site_translation_tier
