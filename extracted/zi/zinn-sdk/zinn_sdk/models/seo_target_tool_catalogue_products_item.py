from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_product_code import SeoProductCode

T = TypeVar("T", bound="SeoTargetToolCatalogueProductsItem")


@_attrs_define
class SeoTargetToolCatalogueProductsItem:
    """
    Attributes:
        code (SeoProductCode): `geo_grid` local rank grid · `reviews` Google/Trustpilot/Tripadvisor reviews · `shopping`
            Google Shopping price and position · `traffic` competitor traffic and top pages · `snapshot` results-page copy
            and picture · `youtube` YouTube rankings · `amazon` Amazon rankings · `sentiment` brand sentiment · `technology`
            technology lookup · `questions` "People also ask" · `brief` content brief from the top ten · `domain_overview`
            any domain's traffic, keywords, top pages and backlink summary (billed in `domain_report`) · `visibility` share
            of search visibility over a phrase set (`rank_check` per phrase) · `trends` Google Trends interest, seasonality
            and related searches (`trends_check` per request).
        unit (str): The unit it is billed in (`geo_point`, `review_read` …).
        feature (str): The Zinn® SEO feature id.
        watchable (bool): Whether it can run on a schedule.
        price_micros (int): One unit, USD micros.
    """

    code: SeoProductCode
    unit: str
    feature: str
    watchable: bool
    price_micros: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code.value

        unit = self.unit

        feature = self.feature

        watchable = self.watchable

        price_micros = self.price_micros

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "unit": unit,
                "feature": feature,
                "watchable": watchable,
                "price_micros": price_micros,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = SeoProductCode(d.pop("code"))

        unit = d.pop("unit")

        feature = d.pop("feature")

        watchable = d.pop("watchable")

        price_micros = d.pop("price_micros")

        seo_target_tool_catalogue_products_item = cls(
            code=code,
            unit=unit,
            feature=feature,
            watchable=watchable,
            price_micros=price_micros,
        )

        seo_target_tool_catalogue_products_item.additional_properties = d
        return seo_target_tool_catalogue_products_item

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
