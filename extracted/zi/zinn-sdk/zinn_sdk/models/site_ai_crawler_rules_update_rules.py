from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_ai_crawler_rules_update_rules_additional_property import (
    SiteAiCrawlerRulesUpdateRulesAdditionalProperty,
)

T = TypeVar("T", bound="SiteAiCrawlerRulesUpdateRules")


@_attrs_define
class SiteAiCrawlerRulesUpdateRules:
    additional_properties: dict[str, SiteAiCrawlerRulesUpdateRulesAdditionalProperty] = _attrs_field(
        init=False, factory=dict
    )

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        for prop_name, prop in self.additional_properties.items():
            field_dict[prop_name] = prop.value

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_ai_crawler_rules_update_rules = cls()

        additional_properties = {}
        for prop_name, prop_dict in d.items():
            additional_property = SiteAiCrawlerRulesUpdateRulesAdditionalProperty(prop_dict)

            additional_properties[prop_name] = additional_property

        site_ai_crawler_rules_update_rules.additional_properties = additional_properties
        return site_ai_crawler_rules_update_rules

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> SiteAiCrawlerRulesUpdateRulesAdditionalProperty:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: SiteAiCrawlerRulesUpdateRulesAdditionalProperty) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
