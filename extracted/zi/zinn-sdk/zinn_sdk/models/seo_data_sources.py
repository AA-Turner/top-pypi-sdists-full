from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.seo_data_account import SeoDataAccount
    from ..models.seo_data_feed import SeoDataFeed
    from ..models.seo_data_source_spec import SeoDataSourceSpec
    from ..models.seo_data_sources_latest import SeoDataSourcesLatest
    from ..models.seo_data_target import SeoDataTarget


T = TypeVar("T", bound="SeoDataSources")


@_attrs_define
class SeoDataSources:
    """
    Attributes:
        site (str):
        sources (list[SeoDataSourceSpec]):
        accounts (list[SeoDataAccount]):
        feeds (list[SeoDataFeed]):
        targets (list[SeoDataTarget]):
        latest (SeoDataSourcesLatest): `{source: {metric: {domain: cell}}}`.
        cadences (list[int]):
        max_competitors (int):
        authority_price_micros (int | None): Zinn® credit per Zinn® Authority check (USD micros).
    """

    site: str
    sources: list[SeoDataSourceSpec]
    accounts: list[SeoDataAccount]
    feeds: list[SeoDataFeed]
    targets: list[SeoDataTarget]
    latest: SeoDataSourcesLatest
    cadences: list[int]
    max_competitors: int
    authority_price_micros: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site = self.site

        sources = []
        for sources_item_data in self.sources:
            sources_item = sources_item_data.to_dict()
            sources.append(sources_item)

        accounts = []
        for accounts_item_data in self.accounts:
            accounts_item = accounts_item_data.to_dict()
            accounts.append(accounts_item)

        feeds = []
        for feeds_item_data in self.feeds:
            feeds_item = feeds_item_data.to_dict()
            feeds.append(feeds_item)

        targets = []
        for targets_item_data in self.targets:
            targets_item = targets_item_data.to_dict()
            targets.append(targets_item)

        latest = self.latest.to_dict()

        cadences = self.cadences

        max_competitors = self.max_competitors

        authority_price_micros: int | None
        authority_price_micros = self.authority_price_micros

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site": site,
                "sources": sources,
                "accounts": accounts,
                "feeds": feeds,
                "targets": targets,
                "latest": latest,
                "cadences": cadences,
                "max_competitors": max_competitors,
                "authority_price_micros": authority_price_micros,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_data_account import SeoDataAccount  # noqa: PLC0415
        from ..models.seo_data_feed import SeoDataFeed  # noqa: PLC0415
        from ..models.seo_data_source_spec import SeoDataSourceSpec  # noqa: PLC0415
        from ..models.seo_data_sources_latest import SeoDataSourcesLatest  # noqa: PLC0415
        from ..models.seo_data_target import SeoDataTarget  # noqa: PLC0415

        d = dict(src_dict)
        site = d.pop("site")

        sources = []
        _sources = d.pop("sources")
        for sources_item_data in _sources:
            sources_item = SeoDataSourceSpec.from_dict(sources_item_data)

            sources.append(sources_item)

        accounts = []
        _accounts = d.pop("accounts")
        for accounts_item_data in _accounts:
            accounts_item = SeoDataAccount.from_dict(accounts_item_data)

            accounts.append(accounts_item)

        feeds = []
        _feeds = d.pop("feeds")
        for feeds_item_data in _feeds:
            feeds_item = SeoDataFeed.from_dict(feeds_item_data)

            feeds.append(feeds_item)

        targets = []
        _targets = d.pop("targets")
        for targets_item_data in _targets:
            targets_item = SeoDataTarget.from_dict(targets_item_data)

            targets.append(targets_item)

        latest = SeoDataSourcesLatest.from_dict(d.pop("latest"))

        cadences = cast(list[int], d.pop("cadences"))

        max_competitors = d.pop("max_competitors")

        def _parse_authority_price_micros(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        authority_price_micros = _parse_authority_price_micros(d.pop("authority_price_micros"))

        seo_data_sources = cls(
            site=site,
            sources=sources,
            accounts=accounts,
            feeds=feeds,
            targets=targets,
            latest=latest,
            cadences=cadences,
            max_competitors=max_competitors,
            authority_price_micros=authority_price_micros,
        )

        seo_data_sources.additional_properties = d
        return seo_data_sources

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
