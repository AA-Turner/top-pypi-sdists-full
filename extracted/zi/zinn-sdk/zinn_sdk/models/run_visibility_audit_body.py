from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.visibility_audit_kind import VisibilityAuditKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="RunVisibilityAuditBody")


@_attrs_define
class RunVisibilityAuditBody:
    """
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
        page_url (str | Unset): Keyword research only — one page of the watched site to research instead of the whole
            site, e.g. `https://example.com/pricing/`. Blank means the whole site.
        seed (str | Unset): Keyword research only — suggestions around one phrase, e.g. `blue widgets`. Blank means the
            site (or `page_url`) is the basis.
        location (str | Unset): Research kinds only (`keyword_research`, `competitors`, `domain_score`) — the market the
            question is asked in, in the customer's own words ("Germany", "de"), as on a tracked keyword. Ignored for any
            other kind. An unresolved market is reported on the audit summary (`market.resolved: false`), never guessed.
        language (str | Unset): Research kinds only — the results language for `location`.
        competitor (str | Unset): `competitors` and `backlinks` only — one rival domain. On `competitors` the run also
            stores the KEYWORD gap, the audit summary's `gap`: the phrases the rival ranks for and this site does not, from
            one exact comparison of both domains' complete rankings (`exact: true`, `total`, and per phrase `keyword`,
            `position`, `search_volume`, `keyword_difficulty`, `keyword_difficulty_type` (easy, medium or hard),
            `cpc_minor`, `traffic`, `intent`, `url`; see `SeoResearchInput.competitor`). On `backlinks` it stores the LINK
            gap, the summary's `link_gap`: the domains linking to the rival and not to this site (`total`, and per domain
            `domain`, `rank`, `backlinks`, `spam_score`, `first_seen`). `compared: false` means the comparison could not be
            made and NO gap is reported.
        rivals (str | Unset): `ai_visibility` only (P5-055) — up to nine rival domains, comma separated. The run also
            reads the AI SHARE OF VOICE from the vendor's archive of ChatGPT and Google AI Overview answers (United States,
            English), stored as the summary's `share_of_voice`: `compared`, `rivals`, `domains` (target first; per domain
            `domain`, `target`, `mentions`, `ai_search_volume`, `share` 0..1 or null, `platforms[]` and the monthly
            `history[]` of `year`, `month`, `mentions`, `ai_search_volume`), `history_missing` (a domain whose history could
            not be read, never drawn at zero), `cited_pages_compared`, `cited_pages[]` (`url`, `mentions`,
            `ai_search_volume`) and `cost_usd`. This read is charged from Zinn® credit at measured cost x 4 even when the
            plan pays for the questions. `compared: false` means the index could not be read and NO share is reported. More
            than nine rivals, or one that is not a domain, is refused `422` before anything is spent.
        related (bool | Unset): `keyword_research` only (P5-058) — the related-searches add-on, its own per-run unit:
            Google's related searches two hops around the `seed` (else the run's most searched phrase) are added to the
            summary's `ideas`, each labelled `source: related`, and the summary's `related` block records `seed`, `asked`,
            `returned`, `cost_usd` and any `error`. Charged from Zinn® credit at its fixed price (`related_keywords_micros`
            on `getVisibilityRunPrice`: measured worst-case cost x 4) whatever pays for the run, and only when the provider
            answered. Ignored on every other kind. Default: False.
        location_code (int | None | Unset): `domain_score` and `competitors` only — one of the twenty vetting markets by
            its location code (e.g. `2752` Sweden), asked in that market's language. It wins over `location` / `language`.
            Absent means worldwide for a domain report and the United States for competitors. Any other code is refused with
            `422` before anything is spent.
    """

    kind: VisibilityAuditKind
    page_url: str | Unset = UNSET
    seed: str | Unset = UNSET
    location: str | Unset = UNSET
    language: str | Unset = UNSET
    competitor: str | Unset = UNSET
    rivals: str | Unset = UNSET
    related: bool | Unset = False
    location_code: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        page_url = self.page_url

        seed = self.seed

        location = self.location

        language = self.language

        competitor = self.competitor

        rivals = self.rivals

        related = self.related

        location_code: int | None | Unset
        if isinstance(self.location_code, Unset):
            location_code = UNSET
        else:
            location_code = self.location_code

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
            }
        )
        if page_url is not UNSET:
            field_dict["page_url"] = page_url
        if seed is not UNSET:
            field_dict["seed"] = seed
        if location is not UNSET:
            field_dict["location"] = location
        if language is not UNSET:
            field_dict["language"] = language
        if competitor is not UNSET:
            field_dict["competitor"] = competitor
        if rivals is not UNSET:
            field_dict["rivals"] = rivals
        if related is not UNSET:
            field_dict["related"] = related
        if location_code is not UNSET:
            field_dict["location_code"] = location_code

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = VisibilityAuditKind(d.pop("kind"))

        page_url = d.pop("page_url", UNSET)

        seed = d.pop("seed", UNSET)

        location = d.pop("location", UNSET)

        language = d.pop("language", UNSET)

        competitor = d.pop("competitor", UNSET)

        rivals = d.pop("rivals", UNSET)

        related = d.pop("related", UNSET)

        def _parse_location_code(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        location_code = _parse_location_code(d.pop("location_code", UNSET))

        run_visibility_audit_body = cls(
            kind=kind,
            page_url=page_url,
            seed=seed,
            location=location,
            language=language,
            competitor=competitor,
            rivals=rivals,
            related=related,
            location_code=location_code,
        )

        run_visibility_audit_body.additional_properties = d
        return run_visibility_audit_body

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
