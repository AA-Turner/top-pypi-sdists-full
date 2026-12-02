from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_seo_summary_index_state import SiteSeoSummaryIndexState
from ..models.site_seo_summary_seo_state import SiteSeoSummarySeoState
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteSeoSummary")


@_attrs_define
class SiteSeoSummary:
    """One site's row-sized SEO answer: is it in the index, and how much authority does it have. Both halves are
    entitlements sold on the Footprint-Free line (`indexing_checks`, `majestic_metrics`), and each reports
    `not_entitled` on its own — a plan may include one and not the other.

    ⛔⛔ **Never conflate a state with a value.** `unknown` is our provider failing, not the customer's site being
    deindexed; `never_checked` is us not having got there yet. Rendering either with the same badge as `not_indexed`
    turns a vendor outage into a fleet-wide "your sites have been deindexed" alarm, which on a PBN triggers exactly the
    panicked rebuild this feature exists to prevent. The same applies to the metrics: `trust_flow: 0` is the provider
    measuring zero, `null` is nobody having looked, and only the first is a reason to drop a domain.

        Attributes:
            index_state (SiteSeoSummaryIndexState): `indexed` / `not_indexed` are measurements. `unknown` is a provider that
                could not answer. `never_checked` is a site the sweep has not reached. `not_entitled` is a plan that does not
                include index checks — a statement about the offer, not the site, and the client should say so rather than
                showing an empty cell. Example: indexed.
            index_is_stale (bool): True when the stored index reading is older than its refresh window. **False when there
                is no reading at all** — an empty cell has no age to warn about. (The single-site payload reports `true` there
                instead, where it means "a refresh is worth its cost"; on a list it means "the number beside me is old".)
                Default: False.
            seo_state (SiteSeoSummarySeoState): `measured` means the provider answered with numbers, **including all
                zeroes**. `not_in_index` means it has never seen this domain — not a measurement of zero authority.
                `never_fetched` means the monthly sweep has not reached this site. `not_entitled` means the plan does not
                include authority metrics. Example: measured.
            seo_is_stale (bool): True only when the next reading is genuinely **OVERDUE** — never merely because the last
                one is old.

                ⛔⛤ Authority is re-measured every 30 days, and this field used to be computed from the 24-hour cache TTL, so
                every healthy site reported `true` for 29 days in every 30 and the whole column read as broken (W39-N, D18960).
                A reading 12 days into a 30-day cadence is the product working. Clients should show the age and
                `seo_next_due_at` always, and the stale treatment only on this flag. Default: False.
            index_checked_at (datetime.datetime | None | Unset): When the index reading was taken; null unless `index_state`
                is a reading.
            seo_measured_at (datetime.datetime | None | Unset): When the authority reading was taken; null unless there is
                one.
            trust_flow (int | None | Unset): Trust Flow, 0-100. **Null means the provider did not supply it**; `0` means it
                measured zero. Only present when `seo_state` is `measured`. Example: 24.
            citation_flow (int | None | Unset): Citation Flow, 0-100. Null when not supplied; `0` is a measurement. Example:
                31.
            referring_domains (int | None | Unset): Distinct domains linking here. Null when not supplied; `0` is a
                measurement. Example: 118.
            external_backlinks (int | None | Unset): Total external backlinks. Null when not supplied; `0` is a measurement.
                The owner asked for backlinks on the list by name (2026-09-03); before W39-N the summary did not carry the
                field, so the column could not have existed however it was rendered. Example: 4210.
            seo_next_due_at (datetime.datetime | None | Unset): When the sweep will next re-measure this domain. Null unless
                there is a reading.

                ⭐ This is what turns an age into information. *"Measured 12 days ago"* invites "so why has nothing happened?";
                *"measured 12 days ago, next reading in 18"* answers it. The client should render both.
            index_next_due_at (datetime.datetime | None | Unset): When the index sweep will next check this domain, taken
                from the stored check rather than re-derived — the sweep owns the cadence ladder. Null when there is no reading,
                or when no further check is scheduled.
            index_previously_indexed (bool | None | Unset): The verdict of the check BEFORE the current one, so a client can
                say *"was indexed, now is not"*. Null when there is no earlier check, or when that check could not tell.
            seo_compared_to (datetime.datetime | None | Unset): When the reading the `*_delta` fields are measured AGAINST
                was taken. Null when there is no comparable earlier reading.

                ⛔ A delta with no date is unreadable — "+4" since yesterday and "+4" since March are opposite facts about a
                domain. A client that shows a delta must show this.
            trust_flow_delta (int | None | Unset): Change in Trust Flow since the reading at `seo_compared_to`.

                ⛔⛤ **`null` IS NOT `0`.** Null means the comparison cannot be made — a first reading, or an earlier one the
                provider had never seen. `0` means measured and unchanged. Rendering null as zero draws a flat line through a
                gap and tells the customer nothing happened, which on a PBN is a decision, not a pixel. Example: 2.
            citation_flow_delta (int | None | Unset): Change in Citation Flow since `seo_compared_to`. Null is not zero.
                Example: -1.
            referring_domains_delta (int | None | Unset): Change in referring domains since `seo_compared_to`. Null is not
                zero. Example: 12.
            external_backlinks_delta (int | None | Unset): Change in external backlinks since `seo_compared_to`. Null is not
                zero. Example: 340.
            domain_rating (int | None | Unset): s1006 (owner D42) — Domain Rating by Ahrefs (https://ahrefs.com/), 0-100, on
                every site whatever the plan: first measured 3 days after the site is added, then monthly. Null = not measured
                yet or no answer — never 0. Any surface showing it must credit "Domain Rating by Ahrefs" (licence term).
                Example: 37.
            domain_rating_measured_at (datetime.datetime | None | Unset): When the Domain Rating was read.
            domain_authority (int | None | Unset): s1014 MOZ-V2 (owner 2026-11-03) — Domain Authority by Moz
                (https://moz.com/), 1-100, free on every LIVE site whatever the plan: first measured 3 days after the site's own
                domain first reached us, then every 30 days. Null = not measured yet or Moz had no answer — never 0. Any surface
                showing it credits "Domain Authority by Moz". Example: 24.
            page_authority (int | None | Unset): Moz Page Authority of the site's homepage, 1-100, from the same reading.
                Example: 31.
            spam_score (int | None | Unset): Moz Spam Score, 0-100 (percent of sites with similar features Moz found
                penalised), from the same reading. 0 is a real, good reading; null is unmeasured. Example: 1.
            moz_measured_at (datetime.datetime | None | Unset): When the Moz reading was taken.
            organic_traffic (int | None | Unset): Estimated monthly search visits to the site's domain, WORLDWIDE (every
                market at once), measured by the platform 3 days after the site went live and every 30 days. 0 is a real
                reading. null with `traffic_measured_at` set means we looked and the domain has no search data; null with
                `traffic_measured_at` null is not measured yet. Example: 104123.
            organic_keywords (int | None | Unset): The number of search phrases that traffic comes from, same reading.
                Example: 2210.
            traffic_measured_at (datetime.datetime | None | Unset): When the search-traffic reading was taken.
    """

    index_state: SiteSeoSummaryIndexState
    seo_state: SiteSeoSummarySeoState
    index_is_stale: bool = False
    seo_is_stale: bool = False
    index_checked_at: datetime.datetime | None | Unset = UNSET
    seo_measured_at: datetime.datetime | None | Unset = UNSET
    trust_flow: int | None | Unset = UNSET
    citation_flow: int | None | Unset = UNSET
    referring_domains: int | None | Unset = UNSET
    external_backlinks: int | None | Unset = UNSET
    seo_next_due_at: datetime.datetime | None | Unset = UNSET
    index_next_due_at: datetime.datetime | None | Unset = UNSET
    index_previously_indexed: bool | None | Unset = UNSET
    seo_compared_to: datetime.datetime | None | Unset = UNSET
    trust_flow_delta: int | None | Unset = UNSET
    citation_flow_delta: int | None | Unset = UNSET
    referring_domains_delta: int | None | Unset = UNSET
    external_backlinks_delta: int | None | Unset = UNSET
    domain_rating: int | None | Unset = UNSET
    domain_rating_measured_at: datetime.datetime | None | Unset = UNSET
    domain_authority: int | None | Unset = UNSET
    page_authority: int | None | Unset = UNSET
    spam_score: int | None | Unset = UNSET
    moz_measured_at: datetime.datetime | None | Unset = UNSET
    organic_traffic: int | None | Unset = UNSET
    organic_keywords: int | None | Unset = UNSET
    traffic_measured_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        index_state = self.index_state.value

        index_is_stale = self.index_is_stale

        seo_state = self.seo_state.value

        seo_is_stale = self.seo_is_stale

        index_checked_at: None | str | Unset
        if isinstance(self.index_checked_at, Unset):
            index_checked_at = UNSET
        elif isinstance(self.index_checked_at, datetime.datetime):
            index_checked_at = self.index_checked_at.isoformat()
        else:
            index_checked_at = self.index_checked_at

        seo_measured_at: None | str | Unset
        if isinstance(self.seo_measured_at, Unset):
            seo_measured_at = UNSET
        elif isinstance(self.seo_measured_at, datetime.datetime):
            seo_measured_at = self.seo_measured_at.isoformat()
        else:
            seo_measured_at = self.seo_measured_at

        trust_flow: int | None | Unset
        if isinstance(self.trust_flow, Unset):
            trust_flow = UNSET
        else:
            trust_flow = self.trust_flow

        citation_flow: int | None | Unset
        if isinstance(self.citation_flow, Unset):
            citation_flow = UNSET
        else:
            citation_flow = self.citation_flow

        referring_domains: int | None | Unset
        if isinstance(self.referring_domains, Unset):
            referring_domains = UNSET
        else:
            referring_domains = self.referring_domains

        external_backlinks: int | None | Unset
        if isinstance(self.external_backlinks, Unset):
            external_backlinks = UNSET
        else:
            external_backlinks = self.external_backlinks

        seo_next_due_at: None | str | Unset
        if isinstance(self.seo_next_due_at, Unset):
            seo_next_due_at = UNSET
        elif isinstance(self.seo_next_due_at, datetime.datetime):
            seo_next_due_at = self.seo_next_due_at.isoformat()
        else:
            seo_next_due_at = self.seo_next_due_at

        index_next_due_at: None | str | Unset
        if isinstance(self.index_next_due_at, Unset):
            index_next_due_at = UNSET
        elif isinstance(self.index_next_due_at, datetime.datetime):
            index_next_due_at = self.index_next_due_at.isoformat()
        else:
            index_next_due_at = self.index_next_due_at

        index_previously_indexed: bool | None | Unset
        if isinstance(self.index_previously_indexed, Unset):
            index_previously_indexed = UNSET
        else:
            index_previously_indexed = self.index_previously_indexed

        seo_compared_to: None | str | Unset
        if isinstance(self.seo_compared_to, Unset):
            seo_compared_to = UNSET
        elif isinstance(self.seo_compared_to, datetime.datetime):
            seo_compared_to = self.seo_compared_to.isoformat()
        else:
            seo_compared_to = self.seo_compared_to

        trust_flow_delta: int | None | Unset
        if isinstance(self.trust_flow_delta, Unset):
            trust_flow_delta = UNSET
        else:
            trust_flow_delta = self.trust_flow_delta

        citation_flow_delta: int | None | Unset
        if isinstance(self.citation_flow_delta, Unset):
            citation_flow_delta = UNSET
        else:
            citation_flow_delta = self.citation_flow_delta

        referring_domains_delta: int | None | Unset
        if isinstance(self.referring_domains_delta, Unset):
            referring_domains_delta = UNSET
        else:
            referring_domains_delta = self.referring_domains_delta

        external_backlinks_delta: int | None | Unset
        if isinstance(self.external_backlinks_delta, Unset):
            external_backlinks_delta = UNSET
        else:
            external_backlinks_delta = self.external_backlinks_delta

        domain_rating: int | None | Unset
        if isinstance(self.domain_rating, Unset):
            domain_rating = UNSET
        else:
            domain_rating = self.domain_rating

        domain_rating_measured_at: None | str | Unset
        if isinstance(self.domain_rating_measured_at, Unset):
            domain_rating_measured_at = UNSET
        elif isinstance(self.domain_rating_measured_at, datetime.datetime):
            domain_rating_measured_at = self.domain_rating_measured_at.isoformat()
        else:
            domain_rating_measured_at = self.domain_rating_measured_at

        domain_authority: int | None | Unset
        if isinstance(self.domain_authority, Unset):
            domain_authority = UNSET
        else:
            domain_authority = self.domain_authority

        page_authority: int | None | Unset
        if isinstance(self.page_authority, Unset):
            page_authority = UNSET
        else:
            page_authority = self.page_authority

        spam_score: int | None | Unset
        if isinstance(self.spam_score, Unset):
            spam_score = UNSET
        else:
            spam_score = self.spam_score

        moz_measured_at: None | str | Unset
        if isinstance(self.moz_measured_at, Unset):
            moz_measured_at = UNSET
        elif isinstance(self.moz_measured_at, datetime.datetime):
            moz_measured_at = self.moz_measured_at.isoformat()
        else:
            moz_measured_at = self.moz_measured_at

        organic_traffic: int | None | Unset
        if isinstance(self.organic_traffic, Unset):
            organic_traffic = UNSET
        else:
            organic_traffic = self.organic_traffic

        organic_keywords: int | None | Unset
        if isinstance(self.organic_keywords, Unset):
            organic_keywords = UNSET
        else:
            organic_keywords = self.organic_keywords

        traffic_measured_at: None | str | Unset
        if isinstance(self.traffic_measured_at, Unset):
            traffic_measured_at = UNSET
        elif isinstance(self.traffic_measured_at, datetime.datetime):
            traffic_measured_at = self.traffic_measured_at.isoformat()
        else:
            traffic_measured_at = self.traffic_measured_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "index_state": index_state,
                "index_is_stale": index_is_stale,
                "seo_state": seo_state,
                "seo_is_stale": seo_is_stale,
            }
        )
        if index_checked_at is not UNSET:
            field_dict["index_checked_at"] = index_checked_at
        if seo_measured_at is not UNSET:
            field_dict["seo_measured_at"] = seo_measured_at
        if trust_flow is not UNSET:
            field_dict["trust_flow"] = trust_flow
        if citation_flow is not UNSET:
            field_dict["citation_flow"] = citation_flow
        if referring_domains is not UNSET:
            field_dict["referring_domains"] = referring_domains
        if external_backlinks is not UNSET:
            field_dict["external_backlinks"] = external_backlinks
        if seo_next_due_at is not UNSET:
            field_dict["seo_next_due_at"] = seo_next_due_at
        if index_next_due_at is not UNSET:
            field_dict["index_next_due_at"] = index_next_due_at
        if index_previously_indexed is not UNSET:
            field_dict["index_previously_indexed"] = index_previously_indexed
        if seo_compared_to is not UNSET:
            field_dict["seo_compared_to"] = seo_compared_to
        if trust_flow_delta is not UNSET:
            field_dict["trust_flow_delta"] = trust_flow_delta
        if citation_flow_delta is not UNSET:
            field_dict["citation_flow_delta"] = citation_flow_delta
        if referring_domains_delta is not UNSET:
            field_dict["referring_domains_delta"] = referring_domains_delta
        if external_backlinks_delta is not UNSET:
            field_dict["external_backlinks_delta"] = external_backlinks_delta
        if domain_rating is not UNSET:
            field_dict["domain_rating"] = domain_rating
        if domain_rating_measured_at is not UNSET:
            field_dict["domain_rating_measured_at"] = domain_rating_measured_at
        if domain_authority is not UNSET:
            field_dict["domain_authority"] = domain_authority
        if page_authority is not UNSET:
            field_dict["page_authority"] = page_authority
        if spam_score is not UNSET:
            field_dict["spam_score"] = spam_score
        if moz_measured_at is not UNSET:
            field_dict["moz_measured_at"] = moz_measured_at
        if organic_traffic is not UNSET:
            field_dict["organic_traffic"] = organic_traffic
        if organic_keywords is not UNSET:
            field_dict["organic_keywords"] = organic_keywords
        if traffic_measured_at is not UNSET:
            field_dict["traffic_measured_at"] = traffic_measured_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        index_state = SiteSeoSummaryIndexState(d.pop("index_state"))

        index_is_stale = d.pop("index_is_stale")

        seo_state = SiteSeoSummarySeoState(d.pop("seo_state"))

        seo_is_stale = d.pop("seo_is_stale")

        def _parse_index_checked_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                index_checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return index_checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        index_checked_at = _parse_index_checked_at(d.pop("index_checked_at", UNSET))

        def _parse_seo_measured_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                seo_measured_at_type_0 = datetime.datetime.fromisoformat(data)

                return seo_measured_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        seo_measured_at = _parse_seo_measured_at(d.pop("seo_measured_at", UNSET))

        def _parse_trust_flow(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        trust_flow = _parse_trust_flow(d.pop("trust_flow", UNSET))

        def _parse_citation_flow(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        citation_flow = _parse_citation_flow(d.pop("citation_flow", UNSET))

        def _parse_referring_domains(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        referring_domains = _parse_referring_domains(d.pop("referring_domains", UNSET))

        def _parse_external_backlinks(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        external_backlinks = _parse_external_backlinks(d.pop("external_backlinks", UNSET))

        def _parse_seo_next_due_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                seo_next_due_at_type_0 = datetime.datetime.fromisoformat(data)

                return seo_next_due_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        seo_next_due_at = _parse_seo_next_due_at(d.pop("seo_next_due_at", UNSET))

        def _parse_index_next_due_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                index_next_due_at_type_0 = datetime.datetime.fromisoformat(data)

                return index_next_due_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        index_next_due_at = _parse_index_next_due_at(d.pop("index_next_due_at", UNSET))

        def _parse_index_previously_indexed(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        index_previously_indexed = _parse_index_previously_indexed(d.pop("index_previously_indexed", UNSET))

        def _parse_seo_compared_to(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                seo_compared_to_type_0 = datetime.datetime.fromisoformat(data)

                return seo_compared_to_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        seo_compared_to = _parse_seo_compared_to(d.pop("seo_compared_to", UNSET))

        def _parse_trust_flow_delta(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        trust_flow_delta = _parse_trust_flow_delta(d.pop("trust_flow_delta", UNSET))

        def _parse_citation_flow_delta(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        citation_flow_delta = _parse_citation_flow_delta(d.pop("citation_flow_delta", UNSET))

        def _parse_referring_domains_delta(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        referring_domains_delta = _parse_referring_domains_delta(d.pop("referring_domains_delta", UNSET))

        def _parse_external_backlinks_delta(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        external_backlinks_delta = _parse_external_backlinks_delta(d.pop("external_backlinks_delta", UNSET))

        def _parse_domain_rating(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        domain_rating = _parse_domain_rating(d.pop("domain_rating", UNSET))

        def _parse_domain_rating_measured_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                domain_rating_measured_at_type_0 = datetime.datetime.fromisoformat(data)

                return domain_rating_measured_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        domain_rating_measured_at = _parse_domain_rating_measured_at(d.pop("domain_rating_measured_at", UNSET))

        def _parse_domain_authority(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        domain_authority = _parse_domain_authority(d.pop("domain_authority", UNSET))

        def _parse_page_authority(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        page_authority = _parse_page_authority(d.pop("page_authority", UNSET))

        def _parse_spam_score(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        spam_score = _parse_spam_score(d.pop("spam_score", UNSET))

        def _parse_moz_measured_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                moz_measured_at_type_0 = datetime.datetime.fromisoformat(data)

                return moz_measured_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        moz_measured_at = _parse_moz_measured_at(d.pop("moz_measured_at", UNSET))

        def _parse_organic_traffic(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        organic_traffic = _parse_organic_traffic(d.pop("organic_traffic", UNSET))

        def _parse_organic_keywords(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        organic_keywords = _parse_organic_keywords(d.pop("organic_keywords", UNSET))

        def _parse_traffic_measured_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                traffic_measured_at_type_0 = datetime.datetime.fromisoformat(data)

                return traffic_measured_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        traffic_measured_at = _parse_traffic_measured_at(d.pop("traffic_measured_at", UNSET))

        site_seo_summary = cls(
            index_state=index_state,
            index_is_stale=index_is_stale,
            seo_state=seo_state,
            seo_is_stale=seo_is_stale,
            index_checked_at=index_checked_at,
            seo_measured_at=seo_measured_at,
            trust_flow=trust_flow,
            citation_flow=citation_flow,
            referring_domains=referring_domains,
            external_backlinks=external_backlinks,
            seo_next_due_at=seo_next_due_at,
            index_next_due_at=index_next_due_at,
            index_previously_indexed=index_previously_indexed,
            seo_compared_to=seo_compared_to,
            trust_flow_delta=trust_flow_delta,
            citation_flow_delta=citation_flow_delta,
            referring_domains_delta=referring_domains_delta,
            external_backlinks_delta=external_backlinks_delta,
            domain_rating=domain_rating,
            domain_rating_measured_at=domain_rating_measured_at,
            domain_authority=domain_authority,
            page_authority=page_authority,
            spam_score=spam_score,
            moz_measured_at=moz_measured_at,
            organic_traffic=organic_traffic,
            organic_keywords=organic_keywords,
            traffic_measured_at=traffic_measured_at,
        )

        site_seo_summary.additional_properties = d
        return site_seo_summary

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
