from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.visibility_audit_kind import VisibilityAuditKind
from ..models.visibility_run_price_currency import VisibilityRunPriceCurrency
from ..models.visibility_run_price_funding import VisibilityRunPriceFunding
from ..types import UNSET, Unset

T = TypeVar("T", bound="VisibilityRunPrice")


@_attrs_define
class VisibilityRunPrice:
    """What one on-demand run costs, in USD micros of Zinn® credit (P5-052).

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
        funding (VisibilityRunPriceFunding): `included`: the plan's monthly checks pay. `per_unit`: units x unit price,
            the exact debit. `credits`: measured-cost estimate x 4 (the charge follows the real bill).
        price_micros (int): USD micros; 0 when included.
        currency (VisibilityRunPriceCurrency):
        minimum_micros (int): The least a charged run costs (USD 0.02).
        share_of_voice_micros (int | Unset): P5-055: the part of `price_micros` that is the AI share-of-voice read asked
            for with `rivals` (its worst-case measured cost x 4, charged from Zinn® credit whatever pays for the questions;
            the charge follows the real bill). 0 when no rivals.
        related_keywords_micros (int | Unset): P5-058: the part of `price_micros` that is the related-searches add-on
            asked for with `related` — its own per-run unit at a fixed price (the measured worst-case cost of one read x 4,
            never under USD 0.02), charged from Zinn® credit whatever pays for the run and only when the provider answered.
            0 when not asked.
    """

    kind: VisibilityAuditKind
    funding: VisibilityRunPriceFunding
    price_micros: int
    currency: VisibilityRunPriceCurrency
    minimum_micros: int
    share_of_voice_micros: int | Unset = UNSET
    related_keywords_micros: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        funding = self.funding.value

        price_micros = self.price_micros

        currency = self.currency.value

        minimum_micros = self.minimum_micros

        share_of_voice_micros = self.share_of_voice_micros

        related_keywords_micros = self.related_keywords_micros

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "funding": funding,
                "price_micros": price_micros,
                "currency": currency,
                "minimum_micros": minimum_micros,
            }
        )
        if share_of_voice_micros is not UNSET:
            field_dict["share_of_voice_micros"] = share_of_voice_micros
        if related_keywords_micros is not UNSET:
            field_dict["related_keywords_micros"] = related_keywords_micros

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = VisibilityAuditKind(d.pop("kind"))

        funding = VisibilityRunPriceFunding(d.pop("funding"))

        price_micros = d.pop("price_micros")

        currency = VisibilityRunPriceCurrency(d.pop("currency"))

        minimum_micros = d.pop("minimum_micros")

        share_of_voice_micros = d.pop("share_of_voice_micros", UNSET)

        related_keywords_micros = d.pop("related_keywords_micros", UNSET)

        visibility_run_price = cls(
            kind=kind,
            funding=funding,
            price_micros=price_micros,
            currency=currency,
            minimum_micros=minimum_micros,
            share_of_voice_micros=share_of_voice_micros,
            related_keywords_micros=related_keywords_micros,
        )

        visibility_run_price.additional_properties = d
        return visibility_run_price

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
