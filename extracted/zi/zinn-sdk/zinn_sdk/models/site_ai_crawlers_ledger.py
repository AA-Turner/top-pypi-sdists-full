from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.site_ai_crawlers_ledger_crawlers_item import SiteAiCrawlersLedgerCrawlersItem


T = TypeVar("T", bound="SiteAiCrawlersLedger")


@_attrs_define
class SiteAiCrawlersLedger:
    """
    Attributes:
        available (bool):
        hours (int):
        crawlers (list[SiteAiCrawlersLedgerCrawlersItem]):
    """

    available: bool
    hours: int
    crawlers: list[SiteAiCrawlersLedgerCrawlersItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        available = self.available

        hours = self.hours

        crawlers = []
        for crawlers_item_data in self.crawlers:
            crawlers_item = crawlers_item_data.to_dict()
            crawlers.append(crawlers_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "available": available,
                "hours": hours,
                "crawlers": crawlers,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_ai_crawlers_ledger_crawlers_item import SiteAiCrawlersLedgerCrawlersItem  # noqa: PLC0415

        d = dict(src_dict)
        available = d.pop("available")

        hours = d.pop("hours")

        crawlers = []
        _crawlers = d.pop("crawlers")
        for crawlers_item_data in _crawlers:
            crawlers_item = SiteAiCrawlersLedgerCrawlersItem.from_dict(crawlers_item_data)

            crawlers.append(crawlers_item)

        site_ai_crawlers_ledger = cls(
            available=available,
            hours=hours,
            crawlers=crawlers,
        )

        site_ai_crawlers_ledger.additional_properties = d
        return site_ai_crawlers_ledger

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
