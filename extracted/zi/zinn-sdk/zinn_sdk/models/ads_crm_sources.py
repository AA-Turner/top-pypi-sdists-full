from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_crm_source import AdsCrmSource


T = TypeVar("T", bound="AdsCrmSources")


@_attrs_define
class AdsCrmSources:
    """
    Attributes:
        currency (str): The ad account's currency: a new source's values are in it.
        sources (list[AdsCrmSource]):
        vendors (list[str]):
        steps (list[str]):
        lead_fields (list[str]):
        call_fields (list[str]):
    """

    currency: str
    sources: list[AdsCrmSource]
    vendors: list[str]
    steps: list[str]
    lead_fields: list[str]
    call_fields: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency

        sources = []
        for sources_item_data in self.sources:
            sources_item = sources_item_data.to_dict()
            sources.append(sources_item)

        vendors = self.vendors

        steps = self.steps

        lead_fields = self.lead_fields

        call_fields = self.call_fields

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "currency": currency,
                "sources": sources,
                "vendors": vendors,
                "steps": steps,
                "lead_fields": lead_fields,
                "call_fields": call_fields,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_crm_source import AdsCrmSource  # noqa: PLC0415

        d = dict(src_dict)
        currency = d.pop("currency")

        sources = []
        _sources = d.pop("sources")
        for sources_item_data in _sources:
            sources_item = AdsCrmSource.from_dict(sources_item_data)

            sources.append(sources_item)

        vendors = cast(list[str], d.pop("vendors"))

        steps = cast(list[str], d.pop("steps"))

        lead_fields = cast(list[str], d.pop("lead_fields"))

        call_fields = cast(list[str], d.pop("call_fields"))

        ads_crm_sources = cls(
            currency=currency,
            sources=sources,
            vendors=vendors,
            steps=steps,
            lead_fields=lead_fields,
            call_fields=call_fields,
        )

        ads_crm_sources.additional_properties = d
        return ads_crm_sources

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
