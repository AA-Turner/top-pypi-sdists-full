from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.plugin_ai_complete_result_currency import PluginAiCompleteResultCurrency
from ..models.plugin_ai_complete_result_funding import PluginAiCompleteResultFunding

if TYPE_CHECKING:
    from ..models.plugin_ai_complete_result_results_item import PluginAiCompleteResultResultsItem


T = TypeVar("T", bound="PluginAiCompleteResult")


@_attrs_define
class PluginAiCompleteResult:
    """
    Attributes:
        funding (PluginAiCompleteResultFunding): `byo`: the org's own key saved in Zinn® paid, and nothing was charged.
        charged_micros (int): Total Zinn® credits debited by this call, USD micros.
        balance_micros (int): The org's balance after this call.
        currency (PluginAiCompleteResultCurrency):
        results (list[PluginAiCompleteResultResultsItem]):
    """

    funding: PluginAiCompleteResultFunding
    charged_micros: int
    balance_micros: int
    currency: PluginAiCompleteResultCurrency
    results: list[PluginAiCompleteResultResultsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        funding = self.funding.value

        charged_micros = self.charged_micros

        balance_micros = self.balance_micros

        currency = self.currency.value

        results = []
        for results_item_data in self.results:
            results_item = results_item_data.to_dict()
            results.append(results_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "funding": funding,
                "charged_micros": charged_micros,
                "balance_micros": balance_micros,
                "currency": currency,
                "results": results,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.plugin_ai_complete_result_results_item import PluginAiCompleteResultResultsItem  # noqa: PLC0415

        d = dict(src_dict)
        funding = PluginAiCompleteResultFunding(d.pop("funding"))

        charged_micros = d.pop("charged_micros")

        balance_micros = d.pop("balance_micros")

        currency = PluginAiCompleteResultCurrency(d.pop("currency"))

        results = []
        _results = d.pop("results")
        for results_item_data in _results:
            results_item = PluginAiCompleteResultResultsItem.from_dict(results_item_data)

            results.append(results_item)

        plugin_ai_complete_result = cls(
            funding=funding,
            charged_micros=charged_micros,
            balance_micros=balance_micros,
            currency=currency,
            results=results,
        )

        plugin_ai_complete_result.additional_properties = d
        return plugin_ai_complete_result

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
