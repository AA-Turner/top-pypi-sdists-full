from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.visibility_audit_kind import VisibilityAuditKind

if TYPE_CHECKING:
    from ..models.visibility_finding import VisibilityFinding
    from ..models.visibility_sample_summary import VisibilitySampleSummary


T = TypeVar("T", bound="VisibilitySample")


@_attrs_define
class VisibilitySample:
    """One tool's published sample reading, of one of Zinn Digital®'s own sites (P5-060). Shaped like an audit so the
    tool's own result view can draw it, labelled "Sample".

        Attributes:
            kind (VisibilityAuditKind): Which product an audit belongs to. `ai_visibility` — do the answer engines cite this
                site, and is it fit to be cited at all. `reputation` — ratings and recent reviews across Google, Trustpilot and
                Tripadvisor. `onpage` — a whole-site technical crawl. `product_data` — who else is selling this customer's
                products on Google Shopping and Amazon, where they come on the shelf, and how their price compares to the
                cheapest seller. `rank` — where this domain sits in the organic results for phrases the customer chose, in the
                market they sell in, checked daily. `backlinks` — the live link profile and what has been gained and lost since
                the last reading. `keyword_research` — which search phrases are worth targeting, how many people search them
                each month, how hard the first page is to break into, and what advertisers pay for a click; each idea in
                `summary.ideas` also carries `difficulty_type` (easy 0-39, medium 40-69, hard 70+; null without a score;
                DAY-0506), `competition` (0-100), `intent` (the vendor's main search intent, or null) and `monthly_searches` (12
                months, oldest first; empty on a run stored before 2026-11-28); an idea the related-searches add-on found
                (P5-058, `related` on `runVisibilityAudit`) also carries `source: related`. `competitors` — which sites compete
                with this domain in the organic results, how much they overlap, and the phrases they win that this domain does
                not. `domain_score` — what a domain is measurably worth in search: its organic traffic, how many phrases it
                ranks for, and what that traffic would cost to buy as advertising. `link_watch` — the individual links the
                customer watches, each page opened by our own fetcher and checked for the link still being there, still followed
                and still carrying its anchor. Part of Backlink Monitoring, never sold on its own, and never charged: no vendor
                is called. `brand_mentions` — which public web pages mention the phrases the customer listens for (a brand, a
                product, a person), in what tone, and how that count moves; each phrase is checked on its own schedule.
                `local_rank` — where a business sits on Google Maps, in the local 3-pack on the results page and in the organic
                results, for chosen keywords searched from chosen towns; each keyword in each town is one check of the plan's
                monthly allowance, never a credit charge. `brand_serp` — brand page 1: what Google's first page shows for the
                customer's brand and up to four variants, each new result read for tone, with an alert on a NEW negative one;
                sold only per check from Zinn® credits (`funding: credits`).
            domain (str): Which of our own sites the reading is of.
            score (int | None): The tool's score; `null` means the reading could not measure it.
            summary (VisibilitySampleSummary): The reading's summary, the same keys the tool's audit carries.
            findings (list[VisibilityFinding]):
            captured_at (datetime.datetime): When the reading was taken.
    """

    kind: VisibilityAuditKind
    domain: str
    score: int | None
    summary: VisibilitySampleSummary
    findings: list[VisibilityFinding]
    captured_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        domain = self.domain

        score: int | None
        score = self.score

        summary = self.summary.to_dict()

        findings = []
        for findings_item_data in self.findings:
            findings_item = findings_item_data.to_dict()
            findings.append(findings_item)

        captured_at = self.captured_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "domain": domain,
                "score": score,
                "summary": summary,
                "findings": findings,
                "captured_at": captured_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.visibility_finding import VisibilityFinding  # noqa: PLC0415
        from ..models.visibility_sample_summary import VisibilitySampleSummary  # noqa: PLC0415

        d = dict(src_dict)
        kind = VisibilityAuditKind(d.pop("kind"))

        domain = d.pop("domain")

        def _parse_score(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        score = _parse_score(d.pop("score"))

        summary = VisibilitySampleSummary.from_dict(d.pop("summary"))

        findings = []
        _findings = d.pop("findings")
        for findings_item_data in _findings:
            findings_item = VisibilityFinding.from_dict(findings_item_data)

            findings.append(findings_item)

        captured_at = datetime.datetime.fromisoformat(d.pop("captured_at"))

        visibility_sample = cls(
            kind=kind,
            domain=domain,
            score=score,
            summary=summary,
            findings=findings,
            captured_at=captured_at,
        )

        visibility_sample.additional_properties = d
        return visibility_sample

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
