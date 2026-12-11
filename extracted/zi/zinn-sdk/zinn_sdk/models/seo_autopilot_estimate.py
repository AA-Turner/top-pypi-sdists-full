from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.seo_autopilot_estimate_band import SeoAutopilotEstimateBand


T = TypeVar("T", bound="SeoAutopilotEstimate")


@_attrs_define
class SeoAutopilotEstimate:
    """
    Attributes:
        amount_minor (int):
        currency (str):
        vendor_budget_minor (int):
        margin_percent (int):
        adult_gambling (bool):
        links_total (int):
        bands (list[SeoAutopilotEstimateBand]):
        expected_delivery_days (int):
        min_minor (int):
        step_minor (int):
        max_minor (int):
        code (str):
        on_sale (bool):
        price_minor (int):
        price_currency (str):
    """

    amount_minor: int
    currency: str
    vendor_budget_minor: int
    margin_percent: int
    adult_gambling: bool
    links_total: int
    bands: list[SeoAutopilotEstimateBand]
    expected_delivery_days: int
    min_minor: int
    step_minor: int
    max_minor: int
    code: str
    on_sale: bool
    price_minor: int
    price_currency: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        amount_minor = self.amount_minor

        currency = self.currency

        vendor_budget_minor = self.vendor_budget_minor

        margin_percent = self.margin_percent

        adult_gambling = self.adult_gambling

        links_total = self.links_total

        bands = []
        for bands_item_data in self.bands:
            bands_item = bands_item_data.to_dict()
            bands.append(bands_item)

        expected_delivery_days = self.expected_delivery_days

        min_minor = self.min_minor

        step_minor = self.step_minor

        max_minor = self.max_minor

        code = self.code

        on_sale = self.on_sale

        price_minor = self.price_minor

        price_currency = self.price_currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "amount_minor": amount_minor,
                "currency": currency,
                "vendor_budget_minor": vendor_budget_minor,
                "margin_percent": margin_percent,
                "adult_gambling": adult_gambling,
                "links_total": links_total,
                "bands": bands,
                "expected_delivery_days": expected_delivery_days,
                "min_minor": min_minor,
                "step_minor": step_minor,
                "max_minor": max_minor,
                "code": code,
                "on_sale": on_sale,
                "price_minor": price_minor,
                "price_currency": price_currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_autopilot_estimate_band import SeoAutopilotEstimateBand  # noqa: PLC0415

        d = dict(src_dict)
        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        vendor_budget_minor = d.pop("vendor_budget_minor")

        margin_percent = d.pop("margin_percent")

        adult_gambling = d.pop("adult_gambling")

        links_total = d.pop("links_total")

        bands = []
        _bands = d.pop("bands")
        for bands_item_data in _bands:
            bands_item = SeoAutopilotEstimateBand.from_dict(bands_item_data)

            bands.append(bands_item)

        expected_delivery_days = d.pop("expected_delivery_days")

        min_minor = d.pop("min_minor")

        step_minor = d.pop("step_minor")

        max_minor = d.pop("max_minor")

        code = d.pop("code")

        on_sale = d.pop("on_sale")

        price_minor = d.pop("price_minor")

        price_currency = d.pop("price_currency")

        seo_autopilot_estimate = cls(
            amount_minor=amount_minor,
            currency=currency,
            vendor_budget_minor=vendor_budget_minor,
            margin_percent=margin_percent,
            adult_gambling=adult_gambling,
            links_total=links_total,
            bands=bands,
            expected_delivery_days=expected_delivery_days,
            min_minor=min_minor,
            step_minor=step_minor,
            max_minor=max_minor,
            code=code,
            on_sale=on_sale,
            price_minor=price_minor,
            price_currency=price_currency,
        )

        seo_autopilot_estimate.additional_properties = d
        return seo_autopilot_estimate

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
