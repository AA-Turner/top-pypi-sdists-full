from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="CreditsOffer")


@_attrs_define
class CreditsOffer:
    """The priced offer to run ONE paused AI action on Zinn® credits instead of the customer's broken own key (owner ruling
    P4-090: pause, explain, offer with the cost shown; never spend without a yes).

        Attributes:
            provider (str): The provider the run would use on our key.
            model (str): The model the run would use (the cheapest verified one).
            max_cost_usd_micros (int): The most this run is billed in credits, USD micros (metered usage can only be lower).
            balance_usd_micros (int): The credit the organization can spend on this action now, USD micros.
    """

    provider: str
    model: str
    max_cost_usd_micros: int
    balance_usd_micros: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        provider = self.provider

        model = self.model

        max_cost_usd_micros = self.max_cost_usd_micros

        balance_usd_micros = self.balance_usd_micros

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "provider": provider,
                "model": model,
                "max_cost_usd_micros": max_cost_usd_micros,
                "balance_usd_micros": balance_usd_micros,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        provider = d.pop("provider")

        model = d.pop("model")

        max_cost_usd_micros = d.pop("max_cost_usd_micros")

        balance_usd_micros = d.pop("balance_usd_micros")

        credits_offer = cls(
            provider=provider,
            model=model,
            max_cost_usd_micros=max_cost_usd_micros,
            balance_usd_micros=balance_usd_micros,
        )

        credits_offer.additional_properties = d
        return credits_offer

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
