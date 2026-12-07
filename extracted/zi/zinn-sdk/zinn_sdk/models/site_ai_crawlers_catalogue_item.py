from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_ai_crawlers_catalogue_item_purpose import SiteAiCrawlersCatalogueItemPurpose

T = TypeVar("T", bound="SiteAiCrawlersCatalogueItem")


@_attrs_define
class SiteAiCrawlersCatalogueItem:
    """
    Attributes:
        key (str):
        vendor (str):
        user_agent (str):
        robots_token (str):
        purpose (SiteAiCrawlersCatalogueItemPurpose):
        robots_only (bool):
    """

    key: str
    vendor: str
    user_agent: str
    robots_token: str
    purpose: SiteAiCrawlersCatalogueItemPurpose
    robots_only: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        vendor = self.vendor

        user_agent = self.user_agent

        robots_token = self.robots_token

        purpose = self.purpose.value

        robots_only = self.robots_only

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "vendor": vendor,
                "user_agent": user_agent,
                "robots_token": robots_token,
                "purpose": purpose,
                "robots_only": robots_only,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        vendor = d.pop("vendor")

        user_agent = d.pop("user_agent")

        robots_token = d.pop("robots_token")

        purpose = SiteAiCrawlersCatalogueItemPurpose(d.pop("purpose"))

        robots_only = d.pop("robots_only")

        site_ai_crawlers_catalogue_item = cls(
            key=key,
            vendor=vendor,
            user_agent=user_agent,
            robots_token=robots_token,
            purpose=purpose,
            robots_only=robots_only,
        )

        site_ai_crawlers_catalogue_item.additional_properties = d
        return site_ai_crawlers_catalogue_item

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
