from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminAiModelPriceUpdate")


@_attrs_define
class AdminAiModelPriceUpdate:
    """
    Attributes:
        input_usd_per_mtok (str): USD per 1,000,000 prompt tokens, as an exact decimal string. Must be greater than zero
            — a zero price is not a cheap model, it is a missing one.
        output_usd_per_mtok (str):
        cached_input_usd_per_mtok (str):
        currency (str | Unset): ISO 4217. Defaults to USD.
        evidence (str | Unset): Where the figure was read. Optional, and strongly wanted: a price with provenance can be
            argued with and one without cannot.
    """

    input_usd_per_mtok: str
    output_usd_per_mtok: str
    cached_input_usd_per_mtok: str
    currency: str | Unset = UNSET
    evidence: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        input_usd_per_mtok = self.input_usd_per_mtok

        output_usd_per_mtok = self.output_usd_per_mtok

        cached_input_usd_per_mtok = self.cached_input_usd_per_mtok

        currency = self.currency

        evidence = self.evidence

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "input_usd_per_mtok": input_usd_per_mtok,
                "output_usd_per_mtok": output_usd_per_mtok,
                "cached_input_usd_per_mtok": cached_input_usd_per_mtok,
            }
        )
        if currency is not UNSET:
            field_dict["currency"] = currency
        if evidence is not UNSET:
            field_dict["evidence"] = evidence

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        input_usd_per_mtok = d.pop("input_usd_per_mtok")

        output_usd_per_mtok = d.pop("output_usd_per_mtok")

        cached_input_usd_per_mtok = d.pop("cached_input_usd_per_mtok")

        currency = d.pop("currency", UNSET)

        evidence = d.pop("evidence", UNSET)

        admin_ai_model_price_update = cls(
            input_usd_per_mtok=input_usd_per_mtok,
            output_usd_per_mtok=output_usd_per_mtok,
            cached_input_usd_per_mtok=cached_input_usd_per_mtok,
            currency=currency,
            evidence=evidence,
        )

        admin_ai_model_price_update.additional_properties = d
        return admin_ai_model_price_update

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
