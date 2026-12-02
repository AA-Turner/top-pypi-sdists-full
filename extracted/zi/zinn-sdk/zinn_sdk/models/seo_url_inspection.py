from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SeoUrlInspection")


@_attrs_define
class SeoUrlInspection:
    """
    Attributes:
        url (str):
        verdict (str): PASS, PARTIAL, FAIL or NEUTRAL (Google's words).
        coverage (str):
        indexing (str | Unset):
        robots (str | Unset):
        fetch (str | Unset):
        last_crawl (str | Unset):
        google_canonical (str | Unset):
        user_canonical (str | Unset):
        crawled_as (str | Unset):
        sitemaps (list[str] | Unset):
        mobile (str | Unset):
        rich_results (str | Unset):
        link (str | Unset): The same report in Search Console.
    """

    url: str
    verdict: str
    coverage: str
    indexing: str | Unset = UNSET
    robots: str | Unset = UNSET
    fetch: str | Unset = UNSET
    last_crawl: str | Unset = UNSET
    google_canonical: str | Unset = UNSET
    user_canonical: str | Unset = UNSET
    crawled_as: str | Unset = UNSET
    sitemaps: list[str] | Unset = UNSET
    mobile: str | Unset = UNSET
    rich_results: str | Unset = UNSET
    link: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        url = self.url

        verdict = self.verdict

        coverage = self.coverage

        indexing = self.indexing

        robots = self.robots

        fetch = self.fetch

        last_crawl = self.last_crawl

        google_canonical = self.google_canonical

        user_canonical = self.user_canonical

        crawled_as = self.crawled_as

        sitemaps: list[str] | Unset = UNSET
        if not isinstance(self.sitemaps, Unset):
            sitemaps = self.sitemaps

        mobile = self.mobile

        rich_results = self.rich_results

        link = self.link

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "url": url,
                "verdict": verdict,
                "coverage": coverage,
            }
        )
        if indexing is not UNSET:
            field_dict["indexing"] = indexing
        if robots is not UNSET:
            field_dict["robots"] = robots
        if fetch is not UNSET:
            field_dict["fetch"] = fetch
        if last_crawl is not UNSET:
            field_dict["last_crawl"] = last_crawl
        if google_canonical is not UNSET:
            field_dict["google_canonical"] = google_canonical
        if user_canonical is not UNSET:
            field_dict["user_canonical"] = user_canonical
        if crawled_as is not UNSET:
            field_dict["crawled_as"] = crawled_as
        if sitemaps is not UNSET:
            field_dict["sitemaps"] = sitemaps
        if mobile is not UNSET:
            field_dict["mobile"] = mobile
        if rich_results is not UNSET:
            field_dict["rich_results"] = rich_results
        if link is not UNSET:
            field_dict["link"] = link

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        url = d.pop("url")

        verdict = d.pop("verdict")

        coverage = d.pop("coverage")

        indexing = d.pop("indexing", UNSET)

        robots = d.pop("robots", UNSET)

        fetch = d.pop("fetch", UNSET)

        last_crawl = d.pop("last_crawl", UNSET)

        google_canonical = d.pop("google_canonical", UNSET)

        user_canonical = d.pop("user_canonical", UNSET)

        crawled_as = d.pop("crawled_as", UNSET)

        sitemaps = cast(list[str], d.pop("sitemaps", UNSET))

        mobile = d.pop("mobile", UNSET)

        rich_results = d.pop("rich_results", UNSET)

        link = d.pop("link", UNSET)

        seo_url_inspection = cls(
            url=url,
            verdict=verdict,
            coverage=coverage,
            indexing=indexing,
            robots=robots,
            fetch=fetch,
            last_crawl=last_crawl,
            google_canonical=google_canonical,
            user_canonical=user_canonical,
            crawled_as=crawled_as,
            sitemaps=sitemaps,
            mobile=mobile,
            rich_results=rich_results,
            link=link,
        )

        seo_url_inspection.additional_properties = d
        return seo_url_inspection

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
