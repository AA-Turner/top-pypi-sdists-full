from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.visibility_audit_kind import VisibilityAuditKind
from ..models.visibility_target_funding import VisibilityTargetFunding
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.mention_phrase_state import MentionPhraseState
    from ..models.review_profile import ReviewProfile
    from ..models.tracked_keyword import TrackedKeyword
    from ..models.tracked_product import TrackedProduct
    from ..models.visibility_target_credit_holds import VisibilityTargetCreditHolds
    from ..models.visibility_target_profile_lookup import VisibilityTargetProfileLookup
    from ..models.watched_link import WatchedLink


T = TypeVar("T", bound="VisibilityTarget")


@_attrs_define
class VisibilityTarget:
    """A domain this organisation is watching, and how.

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        domain (str): The hostname, normalised.
        is_external (bool): True when this is not one of this organisation's own domains — a competitor or a prospect.
            Only external targets count against the plan's allowance. A domain is the organisation's own when it is a hosted
            site's primary domain or alias, a hostname attached to a hosted site, or a domain registered with or connected
            to us — the same rule `listVisibilityDomainOptions` offers domains by. Decided once, when the domain is added.
        kinds (list[VisibilityAuditKind]):
        cadence_days (int): Days between scheduled audits. `0` means paused — **not** deleted. History and settings
            survive and it resumes with no further action.
        funding (VisibilityTargetFunding | Unset): Who pays for the products the organisation's plan does NOT hold.
            `plan` (the default): they are not run. `credits`: they run pay-per-use from Zinn® credits at the per-unit
            prices in `getSeoAccount` — rank tracking, AI visibility, on-page audit, link watch, keyword research,
            competitors, domain score and brand page 1. A product the plan holds always runs on the plan and is never
            charged twice.
        brand_terms (list[str] | Unset): Brand page 1's searches as the customer set them (`setVisibilityBrandTerms`).
            Empty means the brand name (or, failing that, the domain) is the one search.
        credit_holds (VisibilityTargetCreditHolds | Unset): Products held for want of Zinn® credit, with the moment each
            was held. A top-up resumes them on the next sweep, oldest first; nothing is dropped.
        label (str | Unset): The customer's own label for this domain.
        brand (str | Unset): The trading name to look for in an answer engine's reply. Genuinely separate from the
            domain — an answer that recommends a business by name without printing its URL has still mentioned them.
        category (str | Unset): What this business sells, in the customer's own words. The questions asked of the answer
            engines are built from it, so it is the single field that decides whether an AI-visibility reading is worth
            anything. Empty means generic questions are asked and the reading is weaker for it.
        market (str | Unset): Where the business sells. Used with `category` to build the questions.
        site_id (None | Unset | UUID): The site this target corresponds to, when it is one of ours.
        next_due_at (datetime.datetime | None | Unset):
        last_audit_at (datetime.datetime | None | Unset):
        review_profiles (list[ReviewProfile] | Unset):
        profile_candidates (list[ReviewProfile] | Unset): What the last `lookupVisibilityReviewProfiles` search found.
            Candidates only — the reputation check reads `review_profiles`, and a candidate becomes one when the customer
            confirms it.
        profile_lookup (VisibilityTargetProfileLookup | Unset): The last review-profile search's state. Empty when none
            was ever run.
        products (list[TrackedProduct] | Unset): The products this organisation has asked us to price-track.
        merchant_names (list[str] | Unset): How this business appears as a **seller** on the marketplaces. Confirmed by
            the customer and never inferred: Google Shopping publishes a seller name and no domain on its listings, so
            without this we can price the shelf but cannot say which offer on it is theirs. Empty means the product-data
            audit reports `product_seller_unknown` rather than claiming they are not listed.
        keywords (list[TrackedKeyword] | Unset): The search phrases this organisation tracks its position for. Customer-
            supplied and never derived: asking a vendor which phrases a domain already ranks for would return exactly the
            set a rank-tracking product has nothing to say about, and would cost money to find out.
        prompts (list[str] | Unset): The customer's own questions for the AI answer engines. Empty means the default
            questions built from `category` and `market`. Bounded by the `prompts` allowance.
        watched_links (list[WatchedLink] | Unset): The individual links the customer watches pointing at this domain.
            What each link was found to be is a reading on the latest `link_watch` audit, not here. Bounded by the `links`
            allowance.
        mention_phrases (list[MentionPhraseState] | Unset): The phrases this organisation listens for on this domain
            (brand mentions), each with its own schedule as the checks actually left it.
        own_pages (list[str] | Unset): The brand's own pages on other people's sites, as bare host/path prefixes
            (`wordpress.org/plugins/zinn-cache`). A mention on one is not stored.
    """

    id: UUID
    domain: str
    is_external: bool
    kinds: list[VisibilityAuditKind]
    cadence_days: int
    funding: VisibilityTargetFunding | Unset = UNSET
    brand_terms: list[str] | Unset = UNSET
    credit_holds: VisibilityTargetCreditHolds | Unset = UNSET
    label: str | Unset = UNSET
    brand: str | Unset = UNSET
    category: str | Unset = UNSET
    market: str | Unset = UNSET
    site_id: None | Unset | UUID = UNSET
    next_due_at: datetime.datetime | None | Unset = UNSET
    last_audit_at: datetime.datetime | None | Unset = UNSET
    review_profiles: list[ReviewProfile] | Unset = UNSET
    profile_candidates: list[ReviewProfile] | Unset = UNSET
    profile_lookup: VisibilityTargetProfileLookup | Unset = UNSET
    products: list[TrackedProduct] | Unset = UNSET
    merchant_names: list[str] | Unset = UNSET
    keywords: list[TrackedKeyword] | Unset = UNSET
    prompts: list[str] | Unset = UNSET
    watched_links: list[WatchedLink] | Unset = UNSET
    mention_phrases: list[MentionPhraseState] | Unset = UNSET
    own_pages: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        domain = self.domain

        is_external = self.is_external

        kinds = []
        for kinds_item_data in self.kinds:
            kinds_item = kinds_item_data.value
            kinds.append(kinds_item)

        cadence_days = self.cadence_days

        funding: str | Unset = UNSET
        if not isinstance(self.funding, Unset):
            funding = self.funding.value

        brand_terms: list[str] | Unset = UNSET
        if not isinstance(self.brand_terms, Unset):
            brand_terms = self.brand_terms

        credit_holds: dict[str, Any] | Unset = UNSET
        if not isinstance(self.credit_holds, Unset):
            credit_holds = self.credit_holds.to_dict()

        label = self.label

        brand = self.brand

        category = self.category

        market = self.market

        site_id: None | str | Unset
        if isinstance(self.site_id, Unset):
            site_id = UNSET
        elif isinstance(self.site_id, UUID):
            site_id = str(self.site_id)
        else:
            site_id = self.site_id

        next_due_at: None | str | Unset
        if isinstance(self.next_due_at, Unset):
            next_due_at = UNSET
        elif isinstance(self.next_due_at, datetime.datetime):
            next_due_at = self.next_due_at.isoformat()
        else:
            next_due_at = self.next_due_at

        last_audit_at: None | str | Unset
        if isinstance(self.last_audit_at, Unset):
            last_audit_at = UNSET
        elif isinstance(self.last_audit_at, datetime.datetime):
            last_audit_at = self.last_audit_at.isoformat()
        else:
            last_audit_at = self.last_audit_at

        review_profiles: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.review_profiles, Unset):
            review_profiles = []
            for review_profiles_item_data in self.review_profiles:
                review_profiles_item = review_profiles_item_data.to_dict()
                review_profiles.append(review_profiles_item)

        profile_candidates: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.profile_candidates, Unset):
            profile_candidates = []
            for profile_candidates_item_data in self.profile_candidates:
                profile_candidates_item = profile_candidates_item_data.to_dict()
                profile_candidates.append(profile_candidates_item)

        profile_lookup: dict[str, Any] | Unset = UNSET
        if not isinstance(self.profile_lookup, Unset):
            profile_lookup = self.profile_lookup.to_dict()

        products: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.products, Unset):
            products = []
            for products_item_data in self.products:
                products_item = products_item_data.to_dict()
                products.append(products_item)

        merchant_names: list[str] | Unset = UNSET
        if not isinstance(self.merchant_names, Unset):
            merchant_names = self.merchant_names

        keywords: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.keywords, Unset):
            keywords = []
            for keywords_item_data in self.keywords:
                keywords_item = keywords_item_data.to_dict()
                keywords.append(keywords_item)

        prompts: list[str] | Unset = UNSET
        if not isinstance(self.prompts, Unset):
            prompts = self.prompts

        watched_links: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.watched_links, Unset):
            watched_links = []
            for watched_links_item_data in self.watched_links:
                watched_links_item = watched_links_item_data.to_dict()
                watched_links.append(watched_links_item)

        mention_phrases: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.mention_phrases, Unset):
            mention_phrases = []
            for mention_phrases_item_data in self.mention_phrases:
                mention_phrases_item = mention_phrases_item_data.to_dict()
                mention_phrases.append(mention_phrases_item)

        own_pages: list[str] | Unset = UNSET
        if not isinstance(self.own_pages, Unset):
            own_pages = self.own_pages

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "domain": domain,
                "is_external": is_external,
                "kinds": kinds,
                "cadence_days": cadence_days,
            }
        )
        if funding is not UNSET:
            field_dict["funding"] = funding
        if brand_terms is not UNSET:
            field_dict["brand_terms"] = brand_terms
        if credit_holds is not UNSET:
            field_dict["credit_holds"] = credit_holds
        if label is not UNSET:
            field_dict["label"] = label
        if brand is not UNSET:
            field_dict["brand"] = brand
        if category is not UNSET:
            field_dict["category"] = category
        if market is not UNSET:
            field_dict["market"] = market
        if site_id is not UNSET:
            field_dict["site_id"] = site_id
        if next_due_at is not UNSET:
            field_dict["next_due_at"] = next_due_at
        if last_audit_at is not UNSET:
            field_dict["last_audit_at"] = last_audit_at
        if review_profiles is not UNSET:
            field_dict["review_profiles"] = review_profiles
        if profile_candidates is not UNSET:
            field_dict["profile_candidates"] = profile_candidates
        if profile_lookup is not UNSET:
            field_dict["profile_lookup"] = profile_lookup
        if products is not UNSET:
            field_dict["products"] = products
        if merchant_names is not UNSET:
            field_dict["merchant_names"] = merchant_names
        if keywords is not UNSET:
            field_dict["keywords"] = keywords
        if prompts is not UNSET:
            field_dict["prompts"] = prompts
        if watched_links is not UNSET:
            field_dict["watched_links"] = watched_links
        if mention_phrases is not UNSET:
            field_dict["mention_phrases"] = mention_phrases
        if own_pages is not UNSET:
            field_dict["own_pages"] = own_pages

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.mention_phrase_state import MentionPhraseState  # noqa: PLC0415
        from ..models.review_profile import ReviewProfile  # noqa: PLC0415
        from ..models.tracked_keyword import TrackedKeyword  # noqa: PLC0415
        from ..models.tracked_product import TrackedProduct  # noqa: PLC0415
        from ..models.visibility_target_credit_holds import VisibilityTargetCreditHolds  # noqa: PLC0415
        from ..models.visibility_target_profile_lookup import VisibilityTargetProfileLookup  # noqa: PLC0415
        from ..models.watched_link import WatchedLink  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        domain = d.pop("domain")

        is_external = d.pop("is_external")

        kinds = []
        _kinds = d.pop("kinds")
        for kinds_item_data in _kinds:
            kinds_item = VisibilityAuditKind(kinds_item_data)

            kinds.append(kinds_item)

        cadence_days = d.pop("cadence_days")

        _funding = d.pop("funding", UNSET)
        funding: VisibilityTargetFunding | Unset
        if isinstance(_funding, Unset):
            funding = UNSET
        else:
            funding = VisibilityTargetFunding(_funding)

        brand_terms = cast(list[str], d.pop("brand_terms", UNSET))

        _credit_holds = d.pop("credit_holds", UNSET)
        credit_holds: VisibilityTargetCreditHolds | Unset
        if isinstance(_credit_holds, Unset):
            credit_holds = UNSET
        else:
            credit_holds = VisibilityTargetCreditHolds.from_dict(_credit_holds)

        label = d.pop("label", UNSET)

        brand = d.pop("brand", UNSET)

        category = d.pop("category", UNSET)

        market = d.pop("market", UNSET)

        def _parse_site_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                site_id_type_0 = UUID(data)

                return site_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        site_id = _parse_site_id(d.pop("site_id", UNSET))

        def _parse_next_due_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                next_due_at_type_0 = datetime.datetime.fromisoformat(data)

                return next_due_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        next_due_at = _parse_next_due_at(d.pop("next_due_at", UNSET))

        def _parse_last_audit_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_audit_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_audit_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_audit_at = _parse_last_audit_at(d.pop("last_audit_at", UNSET))

        _review_profiles = d.pop("review_profiles", UNSET)
        review_profiles: list[ReviewProfile] | Unset = UNSET
        if _review_profiles is not UNSET:
            review_profiles = []
            for review_profiles_item_data in _review_profiles:
                review_profiles_item = ReviewProfile.from_dict(review_profiles_item_data)

                review_profiles.append(review_profiles_item)

        _profile_candidates = d.pop("profile_candidates", UNSET)
        profile_candidates: list[ReviewProfile] | Unset = UNSET
        if _profile_candidates is not UNSET:
            profile_candidates = []
            for profile_candidates_item_data in _profile_candidates:
                profile_candidates_item = ReviewProfile.from_dict(profile_candidates_item_data)

                profile_candidates.append(profile_candidates_item)

        _profile_lookup = d.pop("profile_lookup", UNSET)
        profile_lookup: VisibilityTargetProfileLookup | Unset
        if isinstance(_profile_lookup, Unset):
            profile_lookup = UNSET
        else:
            profile_lookup = VisibilityTargetProfileLookup.from_dict(_profile_lookup)

        _products = d.pop("products", UNSET)
        products: list[TrackedProduct] | Unset = UNSET
        if _products is not UNSET:
            products = []
            for products_item_data in _products:
                products_item = TrackedProduct.from_dict(products_item_data)

                products.append(products_item)

        merchant_names = cast(list[str], d.pop("merchant_names", UNSET))

        _keywords = d.pop("keywords", UNSET)
        keywords: list[TrackedKeyword] | Unset = UNSET
        if _keywords is not UNSET:
            keywords = []
            for keywords_item_data in _keywords:
                keywords_item = TrackedKeyword.from_dict(keywords_item_data)

                keywords.append(keywords_item)

        prompts = cast(list[str], d.pop("prompts", UNSET))

        _watched_links = d.pop("watched_links", UNSET)
        watched_links: list[WatchedLink] | Unset = UNSET
        if _watched_links is not UNSET:
            watched_links = []
            for watched_links_item_data in _watched_links:
                watched_links_item = WatchedLink.from_dict(watched_links_item_data)

                watched_links.append(watched_links_item)

        _mention_phrases = d.pop("mention_phrases", UNSET)
        mention_phrases: list[MentionPhraseState] | Unset = UNSET
        if _mention_phrases is not UNSET:
            mention_phrases = []
            for mention_phrases_item_data in _mention_phrases:
                mention_phrases_item = MentionPhraseState.from_dict(mention_phrases_item_data)

                mention_phrases.append(mention_phrases_item)

        own_pages = cast(list[str], d.pop("own_pages", UNSET))

        visibility_target = cls(
            id=id,
            domain=domain,
            is_external=is_external,
            kinds=kinds,
            cadence_days=cadence_days,
            funding=funding,
            brand_terms=brand_terms,
            credit_holds=credit_holds,
            label=label,
            brand=brand,
            category=category,
            market=market,
            site_id=site_id,
            next_due_at=next_due_at,
            last_audit_at=last_audit_at,
            review_profiles=review_profiles,
            profile_candidates=profile_candidates,
            profile_lookup=profile_lookup,
            products=products,
            merchant_names=merchant_names,
            keywords=keywords,
            prompts=prompts,
            watched_links=watched_links,
            mention_phrases=mention_phrases,
            own_pages=own_pages,
        )

        visibility_target.additional_properties = d
        return visibility_target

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
