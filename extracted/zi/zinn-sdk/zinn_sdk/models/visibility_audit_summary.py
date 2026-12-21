from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="VisibilityAuditSummary")


@_attrs_define
class VisibilityAuditSummary:
    """The product-specific payload — the engine answers and mention rate for `ai_visibility`, the per-platform ratings for
    `reputation`, the crawl totals for `onpage`. For `onpage`, `crawl_truncated` says whether the crawl stopped at its
    page budget: "no issues found" after crawling 100 of 40,000 pages is not a clean site.

    For `rank`, every run carries its **complete** `keywords` array — each phrase, its position, and both AI-citation
    readings — so a client can chart the history from the audit list without a second call. Each row also carries
    `ai_overview_change` and `ai_mode_change`: `"lost"`, `"gained"`, or `null`. ⛔ `null` is *"no comparison could be
    made"* — the surface was absent from one of the two runs, or the citation could not be read — and is **not**
    "unchanged". The run totals `ai_overview_citations_lost` / `_gained` and `ai_mode_citations_lost` / `_gained` count
    those transitions in both directions, per surface. A transition is what raises `visibility.ai_citation.lost` /
    `.gained` and is the only thing that notifies a customer; the `rank_ai_overview_missing` / `rank_ai_mode_missing`
    findings are the corresponding **states**, true on every run until they change.

    A `rank` row's `position` counts the site's best-placed **own country address**: when the site's home page declares
    `hreflang` alternates on other hosts (e.g. `zinndigital.ae` beside `zinndigital.com`) and one of them is placed
    better than the site's own host, `position` and `url` are that variant's and `via` names its host (render *"#1 via
    zinndigital.ae"*); `via` is `null` when the site's own host holds the place. `own_position` is always the site's own
    host's place (`null` = not found). `delta` and the rank-drop alert use `position`, so a country site holding the
    place is never reported as a drop.

    For `ai_visibility`, each `answers[]` row says whether the target was **found** as well as **cited**: `found` is
    `true` when the target's site was among the pages the engine's web search returned (`found_url` is that page,
    `found_count` how many pages the search returned), `false` when the engine searched and the site was absent, and
    `null` when the engine did not search, which means unknown, not "not found". `found: true` with `linked: false` is
    *found but not cited*; `competitors` are the domains cited instead, and `competitor_urls` (index-aligned with
    `competitors`) is the page cited for each, `""` where only the host is known. Each `cited_<engine>` finding's detail
    counts `found_not_cited`.

    """

    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        visibility_audit_summary = cls()

        visibility_audit_summary.additional_properties = d
        return visibility_audit_summary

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
