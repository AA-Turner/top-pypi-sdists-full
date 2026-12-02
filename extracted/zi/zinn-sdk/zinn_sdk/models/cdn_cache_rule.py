from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.cdn_cache_rule_match import CdnCacheRuleMatch
from ..types import UNSET, Unset

T = TypeVar("T", bound="CdnCacheRule")


@_attrs_define
class CdnCacheRule:
    """One cache rule a customer wrote for one site.

    Attributes:
        id (str):
        path (str): The page path, starting with `/`; no spaces, quotes or backslashes.
        match (CdnCacheRuleMatch):
        cache (bool): `false` never caches the matched pages.
        edge_ttl_seconds (int | None | Unset): How long the edge keeps a page; `null` follows the origin. One of
            `ttl_choices`.
        browser_ttl_seconds (int | None | Unset): How long a browser keeps a page; `null` follows the origin. One of
            `ttl_choices`.
    """

    id: str
    path: str
    match: CdnCacheRuleMatch
    cache: bool
    edge_ttl_seconds: int | None | Unset = UNSET
    browser_ttl_seconds: int | None | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        path = self.path

        match = self.match.value

        cache = self.cache

        edge_ttl_seconds: int | None | Unset
        if isinstance(self.edge_ttl_seconds, Unset):
            edge_ttl_seconds = UNSET
        else:
            edge_ttl_seconds = self.edge_ttl_seconds

        browser_ttl_seconds: int | None | Unset
        if isinstance(self.browser_ttl_seconds, Unset):
            browser_ttl_seconds = UNSET
        else:
            browser_ttl_seconds = self.browser_ttl_seconds

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "path": path,
                "match": match,
                "cache": cache,
            }
        )
        if edge_ttl_seconds is not UNSET:
            field_dict["edge_ttl_seconds"] = edge_ttl_seconds
        if browser_ttl_seconds is not UNSET:
            field_dict["browser_ttl_seconds"] = browser_ttl_seconds

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        path = d.pop("path")

        match = CdnCacheRuleMatch(d.pop("match"))

        cache = d.pop("cache")

        def _parse_edge_ttl_seconds(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        edge_ttl_seconds = _parse_edge_ttl_seconds(d.pop("edge_ttl_seconds", UNSET))

        def _parse_browser_ttl_seconds(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        browser_ttl_seconds = _parse_browser_ttl_seconds(d.pop("browser_ttl_seconds", UNSET))

        cdn_cache_rule = cls(
            id=id,
            path=path,
            match=match,
            cache=cache,
            edge_ttl_seconds=edge_ttl_seconds,
            browser_ttl_seconds=browser_ttl_seconds,
        )

        return cdn_cache_rule
