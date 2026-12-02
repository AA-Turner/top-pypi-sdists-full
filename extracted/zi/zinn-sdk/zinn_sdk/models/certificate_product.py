from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..models.certificate_product_category import CertificateProductCategory

if TYPE_CHECKING:
    from ..models.certificate_product_prices_item import CertificateProductPricesItem


T = TypeVar("T", bound="CertificateProduct")


@_attrs_define
class CertificateProduct:
    """One certificate a customer can buy. ⛔ **There is deliberately no cost field** — what the authority charges us lives
    on the catalogue row for the admin margin ledger, and rendered beside the sell price it is a margin leak.

        Attributes:
            code (str): Stable catalogue key — `positive_ssl`, `ev_ssl`, `code_signing_ev`.
            name (str):
            brand (str): The certificate authority — `Sectigo`.
            category (CertificateProductCategory):
            validation_method (str): How the authority proves the customer is entitled to the certificate — `domain`,
                `organization` or `extended`. ⭐ This, not the category, is what separates a certificate Let's Encrypt could
                issue from one it never could.
            included_domains (int): How many names the **price** covers. ⛔⛔ `-1` means a wildcard — one name matching
                unlimited hosts beneath it, **not** unlimited names. `0` means the product is not a website certificate at all
                (code signing, S/MIME). Neither is a small number, and a client that renders `-1` as "minus one domains" is
                describing the opposite product.
            max_period_years (int): Longest term the authority sells, in YEARS (Sectigo sells 1 to 5).
            supports_wildcard (bool):
            warranty_minor (int): What the authority advertises it pays out on a mis-issuance, in minor units. `0` where it
                publishes none.
            warranty_currency (str):
            free_alternative_exists (bool): ⭐⭐ **`true` means Let's Encrypt issues this kind of certificate for nothing**,
                and our own Plesk panels already do it. ⚖️ The owner chose on 2026-08-29 to sell all fifteen and let the
                customer decide — which is only honest if the screen says so, which is why this field exists. Five of the
                fifteen are `true`; the ten that are not (organisation- and extended-validation, code signing, S/MIME) cannot be
                got free anywhere.
            prices (list[CertificateProductPricesItem]): One entry per term the product is sold for. ⛔ Terms are priced
                individually and are **not multiples** — Positive SSL is $6.99 for one year and $12.23 for two, not $13.98 — so
                a client must not derive a missing term.
    """

    code: str
    name: str
    brand: str
    category: CertificateProductCategory
    validation_method: str
    included_domains: int
    max_period_years: int
    supports_wildcard: bool
    warranty_minor: int
    warranty_currency: str
    free_alternative_exists: bool
    prices: list[CertificateProductPricesItem]

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        name = self.name

        brand = self.brand

        category = self.category.value

        validation_method = self.validation_method

        included_domains = self.included_domains

        max_period_years = self.max_period_years

        supports_wildcard = self.supports_wildcard

        warranty_minor = self.warranty_minor

        warranty_currency = self.warranty_currency

        free_alternative_exists = self.free_alternative_exists

        prices = []
        for prices_item_data in self.prices:
            prices_item = prices_item_data.to_dict()
            prices.append(prices_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "code": code,
                "name": name,
                "brand": brand,
                "category": category,
                "validation_method": validation_method,
                "included_domains": included_domains,
                "max_period_years": max_period_years,
                "supports_wildcard": supports_wildcard,
                "warranty_minor": warranty_minor,
                "warranty_currency": warranty_currency,
                "free_alternative_exists": free_alternative_exists,
                "prices": prices,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.certificate_product_prices_item import CertificateProductPricesItem  # noqa: PLC0415

        d = dict(src_dict)
        code = d.pop("code")

        name = d.pop("name")

        brand = d.pop("brand")

        category = CertificateProductCategory(d.pop("category"))

        validation_method = d.pop("validation_method")

        included_domains = d.pop("included_domains")

        max_period_years = d.pop("max_period_years")

        supports_wildcard = d.pop("supports_wildcard")

        warranty_minor = d.pop("warranty_minor")

        warranty_currency = d.pop("warranty_currency")

        free_alternative_exists = d.pop("free_alternative_exists")

        prices = []
        _prices = d.pop("prices")
        for prices_item_data in _prices:
            prices_item = CertificateProductPricesItem.from_dict(prices_item_data)

            prices.append(prices_item)

        certificate_product = cls(
            code=code,
            name=name,
            brand=brand,
            category=category,
            validation_method=validation_method,
            included_domains=included_domains,
            max_period_years=max_period_years,
            supports_wildcard=supports_wildcard,
            warranty_minor=warranty_minor,
            warranty_currency=warranty_currency,
            free_alternative_exists=free_alternative_exists,
            prices=prices,
        )

        return certificate_product
