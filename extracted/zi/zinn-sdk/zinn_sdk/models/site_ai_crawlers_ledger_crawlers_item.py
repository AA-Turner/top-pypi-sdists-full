from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.site_ai_crawlers_ledger_crawlers_item_paths_item import SiteAiCrawlersLedgerCrawlersItemPathsItem


T = TypeVar("T", bound="SiteAiCrawlersLedgerCrawlersItem")


@_attrs_define
class SiteAiCrawlersLedgerCrawlersItem:
    """
    Attributes:
        crawler (str):
        requests (int):
        served (int):
        refused (int):
        bytes_ (int):
        paths (list[SiteAiCrawlersLedgerCrawlersItemPathsItem]):
    """

    crawler: str
    requests: int
    served: int
    refused: int
    bytes_: int
    paths: list[SiteAiCrawlersLedgerCrawlersItemPathsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        crawler = self.crawler

        requests = self.requests

        served = self.served

        refused = self.refused

        bytes_ = self.bytes_

        paths = []
        for paths_item_data in self.paths:
            paths_item = paths_item_data.to_dict()
            paths.append(paths_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "crawler": crawler,
                "requests": requests,
                "served": served,
                "refused": refused,
                "bytes": bytes_,
                "paths": paths,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_ai_crawlers_ledger_crawlers_item_paths_item import SiteAiCrawlersLedgerCrawlersItemPathsItem  # noqa: PLC0415

        d = dict(src_dict)
        crawler = d.pop("crawler")

        requests = d.pop("requests")

        served = d.pop("served")

        refused = d.pop("refused")

        bytes_ = d.pop("bytes")

        paths = []
        _paths = d.pop("paths")
        for paths_item_data in _paths:
            paths_item = SiteAiCrawlersLedgerCrawlersItemPathsItem.from_dict(paths_item_data)

            paths.append(paths_item)

        site_ai_crawlers_ledger_crawlers_item = cls(
            crawler=crawler,
            requests=requests,
            served=served,
            refused=refused,
            bytes_=bytes_,
            paths=paths,
        )

        site_ai_crawlers_ledger_crawlers_item.additional_properties = d
        return site_ai_crawlers_ledger_crawlers_item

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
