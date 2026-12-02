from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ide_assist_model_price_source import IdeAssistModelPriceSource

T = TypeVar("T", bound="IdeAssistModel")


@_attrs_define
class IdeAssistModel:
    """One model the editor's picker may offer, **with its price**. Since 2026-09-09 a model we cannot price is not offered
    at all, so every entry here carries a real figure a customer can read before spending.

        Attributes:
            model (str):
            priced (bool): Always `true`. Kept so an older editor build that reads it keeps working, and because a field
                that is now an invariant is worth stating: **an unpriced model is not offered.** Owner ruling 2026-09-09 — *"it
                can never say unknown!"* — after 33 of the 45 verified models on production had no price and the picker said so.
            default (bool): Whether this is the automatic choice — the cheapest that can do the job.
            input_usd_per_mtok (str): USD per 1,000,000 prompt tokens. A **string**, not a number: an exact decimal to six
                places, and JSON has one number type, which is a float.
            output_usd_per_mtok (str): USD per 1,000,000 completion tokens.
            cached_input_usd_per_mtok (str): USD per 1,000,000 cached prompt tokens.
            currency (str): ISO 4217 — USD on every published list price today.
            price_captured_on (datetime.date): The day the figure was read from the vendor.
            price_source (IdeAssistModelPriceSource): Which ranked source answered.
            price_age_days (int): How old the figure is. The editor shows it beside a stale price rather than hiding the
                model — a freshness problem must not become an availability one.
            price_is_stale (bool): Older than the platform's price-freshness window.
    """

    model: str
    priced: bool
    default: bool
    input_usd_per_mtok: str
    output_usd_per_mtok: str
    cached_input_usd_per_mtok: str
    currency: str
    price_captured_on: datetime.date
    price_source: IdeAssistModelPriceSource
    price_age_days: int
    price_is_stale: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        model = self.model

        priced = self.priced

        default = self.default

        input_usd_per_mtok = self.input_usd_per_mtok

        output_usd_per_mtok = self.output_usd_per_mtok

        cached_input_usd_per_mtok = self.cached_input_usd_per_mtok

        currency = self.currency

        price_captured_on = self.price_captured_on.isoformat()

        price_source = self.price_source.value

        price_age_days = self.price_age_days

        price_is_stale = self.price_is_stale

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "model": model,
                "priced": priced,
                "default": default,
                "input_usd_per_mtok": input_usd_per_mtok,
                "output_usd_per_mtok": output_usd_per_mtok,
                "cached_input_usd_per_mtok": cached_input_usd_per_mtok,
                "currency": currency,
                "price_captured_on": price_captured_on,
                "price_source": price_source,
                "price_age_days": price_age_days,
                "price_is_stale": price_is_stale,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        model = d.pop("model")

        priced = d.pop("priced")

        default = d.pop("default")

        input_usd_per_mtok = d.pop("input_usd_per_mtok")

        output_usd_per_mtok = d.pop("output_usd_per_mtok")

        cached_input_usd_per_mtok = d.pop("cached_input_usd_per_mtok")

        currency = d.pop("currency")

        price_captured_on = datetime.date.fromisoformat(d.pop("price_captured_on"))

        price_source = IdeAssistModelPriceSource(d.pop("price_source"))

        price_age_days = d.pop("price_age_days")

        price_is_stale = d.pop("price_is_stale")

        ide_assist_model = cls(
            model=model,
            priced=priced,
            default=default,
            input_usd_per_mtok=input_usd_per_mtok,
            output_usd_per_mtok=output_usd_per_mtok,
            cached_input_usd_per_mtok=cached_input_usd_per_mtok,
            currency=currency,
            price_captured_on=price_captured_on,
            price_source=price_source,
            price_age_days=price_age_days,
            price_is_stale=price_is_stale,
        )

        ide_assist_model.additional_properties = d
        return ide_assist_model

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
