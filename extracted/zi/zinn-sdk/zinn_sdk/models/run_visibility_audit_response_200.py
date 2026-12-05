from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.visibility_audit_kind import VisibilityAuditKind

T = TypeVar("T", bound="RunVisibilityAuditResponse200")


@_attrs_define
class RunVisibilityAuditResponse200:
    """
    Attributes:
        audit_id (UUID):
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
        target_id (UUID):
        reused (bool):
    """

    audit_id: UUID
    kind: VisibilityAuditKind
    target_id: UUID
    reused: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        audit_id = str(self.audit_id)

        kind = self.kind.value

        target_id = str(self.target_id)

        reused = self.reused

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "audit_id": audit_id,
                "kind": kind,
                "target_id": target_id,
                "reused": reused,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        audit_id = UUID(d.pop("audit_id"))

        kind = VisibilityAuditKind(d.pop("kind"))

        target_id = UUID(d.pop("target_id"))

        reused = d.pop("reused")

        run_visibility_audit_response_200 = cls(
            audit_id=audit_id,
            kind=kind,
            target_id=target_id,
            reused=reused,
        )

        run_visibility_audit_response_200.additional_properties = d
        return run_visibility_audit_response_200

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
