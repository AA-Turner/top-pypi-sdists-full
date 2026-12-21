from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.visibility_audit_kind import VisibilityAuditKind
from ..models.visibility_audit_status import VisibilityAuditStatus
from ..models.visibility_audit_trigger import VisibilityAuditTrigger
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.visibility_audit_fix_offer_type_0 import VisibilityAuditFixOfferType0
    from ..models.visibility_audit_summary import VisibilityAuditSummary
    from ..models.visibility_finding import VisibilityFinding


T = TypeVar("T", bound="VisibilityAudit")


@_attrs_define
class VisibilityAudit:
    """One run of one product against one watched domain.

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        target_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        kind (VisibilityAuditKind): Which product an audit belongs to. `ai_visibility` — do the answer engines cite this
            site, and is it fit to be cited at all. `reputation` — ratings and recent reviews across Google, Trustpilot and
            Tripadvisor. `onpage` — a whole-site technical crawl. `product_data` — who else is selling this customer's
            products on Google Shopping and Amazon, where they come on the shelf, and how their price compares to the
            cheapest seller. `rank` — where this domain sits in the organic results for phrases the customer chose, in the
            market they sell in, checked daily. `backlinks` — the live link profile and what has been gained and lost since
            the last reading. `keyword_research` — which search phrases are worth targeting, how many people search them
            each month, how hard the first page is to break into, and what advertisers pay for a click; each idea in
            `summary.ideas` also carries `difficulty_type` (easy 0-39, medium 40-69, hard 70+, null without a score),
            `competition` (0-100), `intent` (the vendor's main search intent, or null) and `monthly_searches` (12 months,
            oldest first; empty on a run stored before 2026-11-28); an idea the related-searches add-on found (`related` on
            `runVisibilityAudit`) also carries `source: related`. `competitors` — which sites compete with this domain in
            the organic results, how much they overlap, and the phrases they win that this domain does not. `domain_score` —
            what a domain is measurably worth in search: its organic traffic, how many phrases it ranks for, and what that
            traffic would cost to buy as advertising. `link_watch` — the individual links the customer watches, each page
            opened by our own fetcher and checked for the link still being there, still followed and still carrying its
            anchor. Part of Backlink Monitoring, never sold on its own, and never charged: no vendor is called.
            `brand_mentions` — which public web pages mention the phrases the customer listens for (a brand, a product, a
            person), in what tone, and how that count moves; each phrase is checked on its own schedule. `local_rank` —
            where a business sits on Google Maps, in the local 3-pack on the results page and in the organic results, for
            chosen keywords searched from chosen towns; each keyword in each town is one check of the plan's monthly
            allowance, never a credit charge. `brand_serp` — brand page 1: what Google's first page shows for the customer's
            brand and up to four variants, each new result read for tone, with an alert on a NEW negative one; sold only per
            check from Zinn® credits (`funding: credits`).
        status (VisibilityAuditStatus): `partial` is a first-class state, not a tidy-up. An AI-visibility run asks
            several engines and one may be unreachable; a crawl may stop at its page budget. Recording either as `complete`
            would let a shrinking denominator report an improving score — the fewer engines answer, the higher the mention
            rate — which is a failure that arrives looking like good news.
        trigger (VisibilityAuditTrigger | Unset):
        score (int | None | Unset): 0–100, or `null` when nothing could be measured. **`null` is not zero.** Zero means
            we asked and this site is invisible; `null` means we could not ask. A client that renders the second as the
            first tells a paying customer the answer engines have dropped them on a morning when a provider was simply
            unreachable.
        summary (VisibilityAuditSummary | Unset): The product-specific payload — the engine answers and mention rate for
            `ai_visibility`, the per-platform ratings for `reputation`, the crawl totals for `onpage`. For `onpage`,
            `crawl_truncated` says whether the crawl stopped at its page budget: "no issues found" after crawling 100 of
            40,000 pages is not a clean site.

            For `rank`, every run carries its **complete** `keywords` array — each phrase, its position, and both AI-
            citation readings — so a client can chart the history from the audit list without a second call. Each row also
            carries `ai_overview_change` and `ai_mode_change`: `"lost"`, `"gained"`, or `null`. ⛔ `null` is *"no comparison
            could be made"* — the surface was absent from one of the two runs, or the citation could not be read — and is
            **not** "unchanged". The run totals `ai_overview_citations_lost` / `_gained` and `ai_mode_citations_lost` /
            `_gained` count those transitions in both directions, per surface. A transition is what raises
            `visibility.ai_citation.lost` / `.gained` and is the only thing that notifies a customer; the
            `rank_ai_overview_missing` / `rank_ai_mode_missing` findings are the corresponding **states**, true on every run
            until they change.

            A `rank` row's `position` counts the site's best-placed **own country address**: when the site's home page
            declares `hreflang` alternates on other hosts (e.g. `zinndigital.ae` beside `zinndigital.com`) and one of them
            is placed better than the site's own host, `position` and `url` are that variant's and `via` names its host
            (render *"#1 via zinndigital.ae"*); `via` is `null` when the site's own host holds the place. `own_position` is
            always the site's own host's place (`null` = not found). `delta` and the rank-drop alert use `position`, so a
            country site holding the place is never reported as a drop.

            For `ai_visibility`, each `answers[]` row says whether the target was **found** as well as **cited**: `found` is
            `true` when the target's site was among the pages the engine's web search returned (`found_url` is that page,
            `found_count` how many pages the search returned), `false` when the engine searched and the site was absent, and
            `null` when the engine did not search, which means unknown, not "not found". `found: true` with `linked: false`
            is *found but not cited*; `competitors` are the domains cited instead, and `competitor_urls` (index-aligned with
            `competitors`) is the page cited for each, `""` where only the host is known. Each `cited_<engine>` finding's
            detail counts `found_not_cited`.
        charged_micros (int | Unset): What this run cost the **customer** in credit micros. `0` for a scheduled run
            included in the add-on. The response deliberately carries no figure for what it cost Zinn®.
        error (str | Unset): Why a failed or partial run ended as it did — the provider's own words, or, when
            `error_key` is set, the English of that key (for a caller with no catalogue).
        error_key (str | Unset): A refusal key (`refusal.*`) the console renders from its own catalogue in the reader's
            language, when the reason is ours rather than a provider's. Empty when `error` is a provider's own words. Rows
            stored before this field existed are mapped to it too. Example: refusal.visibility.checkDidNotFinish.
        started_at (datetime.datetime | None | Unset):
        finished_at (datetime.datetime | None | Unset):
        findings (list[VisibilityFinding] | Unset):
        fix_offer (None | Unset | VisibilityAuditFixOfferType0): On-page audits with findings only (PKGC-g, g): the one-
            off fix pack that covers the issues found (small pack up to 10 issues, full pack up to 40), or null when nothing
            was found. Buy it as the extra `code`.
    """

    id: UUID
    target_id: UUID
    kind: VisibilityAuditKind
    status: VisibilityAuditStatus
    trigger: VisibilityAuditTrigger | Unset = UNSET
    score: int | None | Unset = UNSET
    summary: VisibilityAuditSummary | Unset = UNSET
    charged_micros: int | Unset = UNSET
    error: str | Unset = UNSET
    error_key: str | Unset = UNSET
    started_at: datetime.datetime | None | Unset = UNSET
    finished_at: datetime.datetime | None | Unset = UNSET
    findings: list[VisibilityFinding] | Unset = UNSET
    fix_offer: None | Unset | VisibilityAuditFixOfferType0 = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.visibility_audit_fix_offer_type_0 import VisibilityAuditFixOfferType0  # noqa: PLC0415

        id = str(self.id)

        target_id = str(self.target_id)

        kind = self.kind.value

        status = self.status.value

        trigger: str | Unset = UNSET
        if not isinstance(self.trigger, Unset):
            trigger = self.trigger.value

        score: int | None | Unset
        if isinstance(self.score, Unset):
            score = UNSET
        else:
            score = self.score

        summary: dict[str, Any] | Unset = UNSET
        if not isinstance(self.summary, Unset):
            summary = self.summary.to_dict()

        charged_micros = self.charged_micros

        error = self.error

        error_key = self.error_key

        started_at: None | str | Unset
        if isinstance(self.started_at, Unset):
            started_at = UNSET
        elif isinstance(self.started_at, datetime.datetime):
            started_at = self.started_at.isoformat()
        else:
            started_at = self.started_at

        finished_at: None | str | Unset
        if isinstance(self.finished_at, Unset):
            finished_at = UNSET
        elif isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        findings: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.findings, Unset):
            findings = []
            for findings_item_data in self.findings:
                findings_item = findings_item_data.to_dict()
                findings.append(findings_item)

        fix_offer: dict[str, Any] | None | Unset
        if isinstance(self.fix_offer, Unset):
            fix_offer = UNSET
        elif isinstance(self.fix_offer, VisibilityAuditFixOfferType0):
            fix_offer = self.fix_offer.to_dict()
        else:
            fix_offer = self.fix_offer

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "target_id": target_id,
                "kind": kind,
                "status": status,
            }
        )
        if trigger is not UNSET:
            field_dict["trigger"] = trigger
        if score is not UNSET:
            field_dict["score"] = score
        if summary is not UNSET:
            field_dict["summary"] = summary
        if charged_micros is not UNSET:
            field_dict["charged_micros"] = charged_micros
        if error is not UNSET:
            field_dict["error"] = error
        if error_key is not UNSET:
            field_dict["error_key"] = error_key
        if started_at is not UNSET:
            field_dict["started_at"] = started_at
        if finished_at is not UNSET:
            field_dict["finished_at"] = finished_at
        if findings is not UNSET:
            field_dict["findings"] = findings
        if fix_offer is not UNSET:
            field_dict["fix_offer"] = fix_offer

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.visibility_audit_fix_offer_type_0 import VisibilityAuditFixOfferType0  # noqa: PLC0415
        from ..models.visibility_audit_summary import VisibilityAuditSummary  # noqa: PLC0415
        from ..models.visibility_finding import VisibilityFinding  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        target_id = UUID(d.pop("target_id"))

        kind = VisibilityAuditKind(d.pop("kind"))

        status = VisibilityAuditStatus(d.pop("status"))

        _trigger = d.pop("trigger", UNSET)
        trigger: VisibilityAuditTrigger | Unset
        if isinstance(_trigger, Unset):
            trigger = UNSET
        else:
            trigger = VisibilityAuditTrigger(_trigger)

        def _parse_score(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        score = _parse_score(d.pop("score", UNSET))

        _summary = d.pop("summary", UNSET)
        summary: VisibilityAuditSummary | Unset
        if isinstance(_summary, Unset):
            summary = UNSET
        else:
            summary = VisibilityAuditSummary.from_dict(_summary)

        charged_micros = d.pop("charged_micros", UNSET)

        error = d.pop("error", UNSET)

        error_key = d.pop("error_key", UNSET)

        def _parse_started_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                started_at_type_0 = datetime.datetime.fromisoformat(data)

                return started_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        started_at = _parse_started_at(d.pop("started_at", UNSET))

        def _parse_finished_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                finished_at_type_0 = datetime.datetime.fromisoformat(data)

                return finished_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        finished_at = _parse_finished_at(d.pop("finished_at", UNSET))

        _findings = d.pop("findings", UNSET)
        findings: list[VisibilityFinding] | Unset = UNSET
        if _findings is not UNSET:
            findings = []
            for findings_item_data in _findings:
                findings_item = VisibilityFinding.from_dict(findings_item_data)

                findings.append(findings_item)

        def _parse_fix_offer(data: object) -> None | Unset | VisibilityAuditFixOfferType0:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                fix_offer_type_0 = VisibilityAuditFixOfferType0.from_dict(data)

                return fix_offer_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | VisibilityAuditFixOfferType0, data)

        fix_offer = _parse_fix_offer(d.pop("fix_offer", UNSET))

        visibility_audit = cls(
            id=id,
            target_id=target_id,
            kind=kind,
            status=status,
            trigger=trigger,
            score=score,
            summary=summary,
            charged_micros=charged_micros,
            error=error,
            error_key=error_key,
            started_at=started_at,
            finished_at=finished_at,
            findings=findings,
            fix_offer=fix_offer,
        )

        visibility_audit.additional_properties = d
        return visibility_audit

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
