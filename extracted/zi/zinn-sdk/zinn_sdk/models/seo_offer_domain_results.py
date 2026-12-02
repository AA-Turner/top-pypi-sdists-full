from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_offer_domain_results_currency import SeoOfferDomainResultsCurrency

if TYPE_CHECKING:
    from ..models.seo_offer_domain_results_results_item import SeoOfferDomainResultsResultsItem


T = TypeVar("T", bound="SeoOfferDomainResults")


@_attrs_define
class SeoOfferDomainResults:
    """
    Attributes:
        currency (SeoOfferDomainResultsCurrency):
        results (list[SeoOfferDomainResultsResultsItem]):
    """

    currency: SeoOfferDomainResultsCurrency
    results: list[SeoOfferDomainResultsResultsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency.value

        results = []
        for results_item_data in self.results:
            results_item = results_item_data.to_dict()
            results.append(results_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "currency": currency,
                "results": results,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_offer_domain_results_results_item import SeoOfferDomainResultsResultsItem  # noqa: PLC0415

        d = dict(src_dict)
        currency = SeoOfferDomainResultsCurrency(d.pop("currency"))

        results = []
        _results = d.pop("results")
        for results_item_data in _results:
            results_item = SeoOfferDomainResultsResultsItem.from_dict(results_item_data)

            results.append(results_item)

        seo_offer_domain_results = cls(
            currency=currency,
            results=results,
        )

        seo_offer_domain_results.additional_properties = d
        return seo_offer_domain_results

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
