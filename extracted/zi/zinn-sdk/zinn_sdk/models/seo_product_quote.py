from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_product_code import SeoProductCode
from ..models.seo_product_quote_currency import SeoProductQuoteCurrency

if TYPE_CHECKING:
    from ..models.seo_product_params import SeoProductParams


T = TypeVar("T", bound="SeoProductQuote")


@_attrs_define
class SeoProductQuote:
    """
    Attributes:
        product (SeoProductCode): `geo_grid` local rank grid (zs-520) · `reviews` Google/Trustpilot/Tripadvisor reviews
            (zs-521) · `shopping` Google Shopping price and position (zs-522) · `traffic` competitor traffic and top pages
            (zs-523) · `snapshot` results-page copy and picture (zs-524) · `youtube` YouTube rankings (zs-525) · `amazon`
            Amazon rankings (zs-526) · `sentiment` brand sentiment (zs-527) · `technology` technology lookup (zs-528) ·
            `questions` "People also ask" (zs-529) · `brief` content brief from the top ten (zs-530) · `domain_overview` any
            domain's traffic, keywords, top pages and backlink summary (zs-653, billed in `domain_report`) · `visibility`
            share of search visibility over a phrase set (zs-654, `rank_check` per phrase) · `trends` Google Trends
            interest, seasonality and related searches (zs-709, `trends_check` per request).
        unit (str):
        units (int):
        price_micros (int): One unit, USD micros.
        cost_micros (int): The whole run.
        params (SeoProductParams): The tool's parameters. `geo_grid`: `phrase`, `lat`, `lng`, `size` (3/5/7/9),
            `spacing_km` (0.2-10), `business` (Google id or name), `domain`, `language` — billed size x size points.
            `reviews`: `profiles` [{`platform` google|trustpilot|tripadvisor, `profile_id` place id / domain / Tripadvisor
            page, `name`}], `location` — billed per platform. `shopping` / `amazon`: `products` [{`title`, `sku`, `asin`}]
            (≤ 100), `sellers` (your seller names), `location`, `language` — billed per product. `youtube`: `phrases` (≤
            100), `own` (your channel or video links), `location`, `language` — per phrase. `snapshot`: `phrases` (≤ 25),
            `device`, `location`, `language` — per phrase. `traffic`: `domains` (≤ 10), `location`, `language` — per domain.
            `technology`: `domains` (≤ 10) — per domain. `sentiment`: `phrases` (≤ 10) — per phrase. `questions` / `brief`:
            `phrase`, `location`, `language` — one unit; `brief` also takes `stop` (≤ 400 of the writer's language's most
            common words, left out of its terms; never billed). `domain_overview`: `domains` (≤ 10), `location`, `language`
            — per domain. `visibility`: `phrases` (≤ 100), `rivals` (≤ 10 domains), `location`, `language` — per phrase.
            `trends`: `phrases` (≤ 5, compared on one scale), `time_range` past_90_days|past_12_months|past_5_years,
            `location`, `language` — one unit.
        balance_micros (int):
        currency (SeoProductQuoteCurrency):
    """

    product: SeoProductCode
    unit: str
    units: int
    price_micros: int
    cost_micros: int
    params: SeoProductParams
    balance_micros: int
    currency: SeoProductQuoteCurrency
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        product = self.product.value

        unit = self.unit

        units = self.units

        price_micros = self.price_micros

        cost_micros = self.cost_micros

        params = self.params.to_dict()

        balance_micros = self.balance_micros

        currency = self.currency.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "product": product,
                "unit": unit,
                "units": units,
                "price_micros": price_micros,
                "cost_micros": cost_micros,
                "params": params,
                "balance_micros": balance_micros,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_product_params import SeoProductParams  # noqa: PLC0415

        d = dict(src_dict)
        product = SeoProductCode(d.pop("product"))

        unit = d.pop("unit")

        units = d.pop("units")

        price_micros = d.pop("price_micros")

        cost_micros = d.pop("cost_micros")

        params = SeoProductParams.from_dict(d.pop("params"))

        balance_micros = d.pop("balance_micros")

        currency = SeoProductQuoteCurrency(d.pop("currency"))

        seo_product_quote = cls(
            product=product,
            unit=unit,
            units=units,
            price_micros=price_micros,
            cost_micros=cost_micros,
            params=params,
            balance_micros=balance_micros,
            currency=currency,
        )

        seo_product_quote.additional_properties = d
        return seo_product_quote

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
