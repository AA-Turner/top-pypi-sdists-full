from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_ai_model_price_price_source import AdminAiModelPricePriceSource
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminAiModelPrice")


@_attrs_define
class AdminAiModelPrice:
    """One AI model's price in USD per million tokens, and the provenance that makes it arguable — which source answered,
    when it was captured, and whether the vendor now publishes something different from what an operator set.

        Attributes:
            model_id (str): Exactly the string a completion response is stamped with.
            provider (str): Which vendor sells it. Display only.
            input_usd_per_mtok (str): USD per 1,000,000 prompt tokens. A **string**, not a number: it is an exact decimal to
                six places and JSON has one number type, which is a float.
            output_usd_per_mtok (str): USD per 1,000,000 completion tokens.
            cached_input_usd_per_mtok (str): USD per 1,000,000 prompt tokens served from the provider's cache.
            currency (str): ISO 4217. USD on every published list price today.
            captured_on (datetime.date): The day this figure was read from the vendor.
            age_days (int): How old the figure is. A number rather than a rendered phrase, because the console renders it in
                every locale it serves.
            is_stale (bool): Older than the freshness window. **Still offered** — a real figure that has not been re-
                checked, shown with its age. Hiding it would turn a freshness problem into an availability problem and conceal
                the thing that needs fixing.
            price_source (AdminAiModelPricePriceSource): Which ranked source answered. `operator` is a human who read our
                invoice and outranks everything; `measured` is a call on our own account that disagreed with the published
                figure (the price of record follows the measurement); `vendor` is the automated refresh; `shipped` is the hand-
                verified table in the engine image; `alias` is a dated snapshot inheriting its base model's price. Deliberately
                the same field name the editor's picker uses (`IdeAssistModel.price_source`) — one fact, one name, across both
                surfaces.
            evidence (str): What was read — an invoice reference, a pricing-page URL, a feed name.
            set_by (str): Who set it, when a human did. Empty for the refresh.
            vendor_disagrees_input (None | str | Unset): What the vendor now publishes, when it differs from an operator's
                figure. The operator's price keeps serving; this is the signal that the world moved.
            vendor_disagrees_output (None | str | Unset):
    """

    model_id: str
    provider: str
    input_usd_per_mtok: str
    output_usd_per_mtok: str
    cached_input_usd_per_mtok: str
    currency: str
    captured_on: datetime.date
    age_days: int
    is_stale: bool
    price_source: AdminAiModelPricePriceSource
    evidence: str
    set_by: str
    vendor_disagrees_input: None | str | Unset = UNSET
    vendor_disagrees_output: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        model_id = self.model_id

        provider = self.provider

        input_usd_per_mtok = self.input_usd_per_mtok

        output_usd_per_mtok = self.output_usd_per_mtok

        cached_input_usd_per_mtok = self.cached_input_usd_per_mtok

        currency = self.currency

        captured_on = self.captured_on.isoformat()

        age_days = self.age_days

        is_stale = self.is_stale

        price_source = self.price_source.value

        evidence = self.evidence

        set_by = self.set_by

        vendor_disagrees_input: None | str | Unset
        if isinstance(self.vendor_disagrees_input, Unset):
            vendor_disagrees_input = UNSET
        else:
            vendor_disagrees_input = self.vendor_disagrees_input

        vendor_disagrees_output: None | str | Unset
        if isinstance(self.vendor_disagrees_output, Unset):
            vendor_disagrees_output = UNSET
        else:
            vendor_disagrees_output = self.vendor_disagrees_output

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "model_id": model_id,
                "provider": provider,
                "input_usd_per_mtok": input_usd_per_mtok,
                "output_usd_per_mtok": output_usd_per_mtok,
                "cached_input_usd_per_mtok": cached_input_usd_per_mtok,
                "currency": currency,
                "captured_on": captured_on,
                "age_days": age_days,
                "is_stale": is_stale,
                "price_source": price_source,
                "evidence": evidence,
                "set_by": set_by,
            }
        )
        if vendor_disagrees_input is not UNSET:
            field_dict["vendor_disagrees_input"] = vendor_disagrees_input
        if vendor_disagrees_output is not UNSET:
            field_dict["vendor_disagrees_output"] = vendor_disagrees_output

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        model_id = d.pop("model_id")

        provider = d.pop("provider")

        input_usd_per_mtok = d.pop("input_usd_per_mtok")

        output_usd_per_mtok = d.pop("output_usd_per_mtok")

        cached_input_usd_per_mtok = d.pop("cached_input_usd_per_mtok")

        currency = d.pop("currency")

        captured_on = datetime.date.fromisoformat(d.pop("captured_on"))

        age_days = d.pop("age_days")

        is_stale = d.pop("is_stale")

        price_source = AdminAiModelPricePriceSource(d.pop("price_source"))

        evidence = d.pop("evidence")

        set_by = d.pop("set_by")

        def _parse_vendor_disagrees_input(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        vendor_disagrees_input = _parse_vendor_disagrees_input(d.pop("vendor_disagrees_input", UNSET))

        def _parse_vendor_disagrees_output(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        vendor_disagrees_output = _parse_vendor_disagrees_output(d.pop("vendor_disagrees_output", UNSET))

        admin_ai_model_price = cls(
            model_id=model_id,
            provider=provider,
            input_usd_per_mtok=input_usd_per_mtok,
            output_usd_per_mtok=output_usd_per_mtok,
            cached_input_usd_per_mtok=cached_input_usd_per_mtok,
            currency=currency,
            captured_on=captured_on,
            age_days=age_days,
            is_stale=is_stale,
            price_source=price_source,
            evidence=evidence,
            set_by=set_by,
            vendor_disagrees_input=vendor_disagrees_input,
            vendor_disagrees_output=vendor_disagrees_output,
        )

        admin_ai_model_price.additional_properties = d
        return admin_ai_model_price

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
