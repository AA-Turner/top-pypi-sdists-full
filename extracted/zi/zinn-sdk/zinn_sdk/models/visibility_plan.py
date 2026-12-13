from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.visibility_audit_kind import VisibilityAuditKind
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.seo_allowances import SeoAllowances
    from ..models.visibility_plan_rank_check_cadence_type_0 import VisibilityPlanRankCheckCadenceType0


T = TypeVar("T", bound="VisibilityPlan")


@_attrs_define
class VisibilityPlan:
    """
    Attributes:
        products (list[VisibilityAuditKind]):
        from_plan (list[VisibilityAuditKind]): Products granted by the plan or a bundle rather than by a standalone add-
            on. An upsell surface reads this and says "included in your plan" instead of offering to sell a capability the
            customer already holds.
        sellable (list[VisibilityAuditKind]):
        external_allowance (int): External targets allowed; -1 is unlimited.
        external_used (int):
        external_remaining (int | Unset): Room for more external targets; -1 is unlimited.
        seo_basics_start_when_paid (bool | Unset): True while the organisation is on a site trial only (TRIALCUT, owner
            2026-12-03). A trial gets no free SEO basics (index checks, Trust Flow, rank phrases); they start the moment it
            moves to a paid plan. A surface shows that notice instead of an upsell.
        byo_seo_providers (list[str] | Unset): SEO providers this organisation has connected its **own** API key for, by
            name (`majestic`, `ahrefs`, `moz`, `dataforseo_backlinks`). Their checks run against the customer's own
            subscription and cost nothing here.

            An upsell surface reads this alongside `from_plan`: a customer with a connected key already has the data and
            must not be offered it. ⛔ An **empty array** means "none connected", which is a positive fact you may act on.
            The field being **absent** means the engine predates it — fall back to inferring from `products` rather than
            asserting the customer has nothing, because those two look identical and only one of them is a measurement.

            Measured rather than recorded: a provider appears here only when a working client can be built from the stored
            credential, so a key revoked at the provider stops being listed.
        product_allowance (int | Unset): How many products this organisation may price-track. A **separate** allowance
            from `external_allowance` on purpose: a target is a domain and costs the same whatever it sells, while a product
            is a billable marketplace shelf. `0` means the product-data add-on is not held.
        mention_phrase_allowance (int | Unset): How many phrases this organisation may listen for across the web (brand
            mentions), across all its domains. `-1` means unlimited; `0` means brand mentions is not held.
        mention_check_allowance (int | Unset): How many brand-mention checks a month the plan includes. `-1` means
            unlimited.
        mention_checks_used (int | Unset): Brand-mention checks already used this calendar month (UTC) — the same figure
            the scheduled checks spend against, so the screen cannot promise room they will not honour.
        keyword_allowance (int | Unset): How many search phrases this organisation may track positions for. A **third**
            separate allowance, distinct from both `external_allowance` and `product_allowance`, because the units are
            priced differently and are not interchangeable: a phrase costs between $0.0006 and $0.006 a check depending on
            how deep the results have to be read, a tracked product is a marketplace shelf, and a target is a domain. `0`
            means the rank-tracking add-on is not held.
        versions_allowance (int | Unset): How many Google versions (a location and language a phrase is checked from)
            each tracked domain may use — V1's rank axis: Rank Tracking Starter 10, Pro 25, Agency 100, plus 10 per "+10
            Google versions" pack. `-1` means not metered (rank tracking from a hosting plan, a retired add-on, or a staff
            organisation). Saving phrases that ADD a version past it is refused
            (`refusal.visibility.planChecksGoogleVersions`); versions a domain already has above a lowered limit are kept.
        rank_check_cadence (None | Unset | VisibilityPlanRankCheckCadenceType0): How often this organisation's rank
            phrases are checked right now, and why. `null` when rank tracking is not held. Read from the same helper the
            scheduled sweep asks at the point of spend, so the screen and the sweep cannot disagree. A plan whose month-to-
            date supplier spend, plus the rest of the month's weekly checks at the worst price, reaches 50% of what the
            customer pays for it is checked weekly until the month resets (`reason: budget_reached`, with `resumes_at`) —
            V1's rule since 2026-09-27; rank tracking included by a hosting plan is never budgeted.
        allowances (SeoAllowances | Unset): Every allowance a V1-parity SEO tier sells, metered at the point of use.
            Monthly: `audits` (site audits), `refreshes` (backlink profile readings), `lists` (keyword research requests),
            `reports` (domain-score and competitor reads). Standing: `prompts` (AI questions asked per check, summed over AI
            targets), `links` (watched links), `profiles` (domains whose backlink profile is watched). A use past a cap is
            refused with `422` naming the allowance; nothing set up is deleted when a plan shrinks — the point of use stops
            at the cap, oldest first.
        credit_balance_micros (int | Unset): The organisation's Zinn® credit balance in USD micros.
    """

    products: list[VisibilityAuditKind]
    from_plan: list[VisibilityAuditKind]
    sellable: list[VisibilityAuditKind]
    external_allowance: int
    external_used: int
    external_remaining: int | Unset = UNSET
    seo_basics_start_when_paid: bool | Unset = UNSET
    byo_seo_providers: list[str] | Unset = UNSET
    product_allowance: int | Unset = UNSET
    mention_phrase_allowance: int | Unset = UNSET
    mention_check_allowance: int | Unset = UNSET
    mention_checks_used: int | Unset = UNSET
    keyword_allowance: int | Unset = UNSET
    versions_allowance: int | Unset = UNSET
    rank_check_cadence: None | Unset | VisibilityPlanRankCheckCadenceType0 = UNSET
    allowances: SeoAllowances | Unset = UNSET
    credit_balance_micros: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.visibility_plan_rank_check_cadence_type_0 import VisibilityPlanRankCheckCadenceType0  # noqa: PLC0415

        products = []
        for products_item_data in self.products:
            products_item = products_item_data.value
            products.append(products_item)

        from_plan = []
        for from_plan_item_data in self.from_plan:
            from_plan_item = from_plan_item_data.value
            from_plan.append(from_plan_item)

        sellable = []
        for sellable_item_data in self.sellable:
            sellable_item = sellable_item_data.value
            sellable.append(sellable_item)

        external_allowance = self.external_allowance

        external_used = self.external_used

        external_remaining = self.external_remaining

        seo_basics_start_when_paid = self.seo_basics_start_when_paid

        byo_seo_providers: list[str] | Unset = UNSET
        if not isinstance(self.byo_seo_providers, Unset):
            byo_seo_providers = self.byo_seo_providers

        product_allowance = self.product_allowance

        mention_phrase_allowance = self.mention_phrase_allowance

        mention_check_allowance = self.mention_check_allowance

        mention_checks_used = self.mention_checks_used

        keyword_allowance = self.keyword_allowance

        versions_allowance = self.versions_allowance

        rank_check_cadence: dict[str, Any] | None | Unset
        if isinstance(self.rank_check_cadence, Unset):
            rank_check_cadence = UNSET
        elif isinstance(self.rank_check_cadence, VisibilityPlanRankCheckCadenceType0):
            rank_check_cadence = self.rank_check_cadence.to_dict()
        else:
            rank_check_cadence = self.rank_check_cadence

        allowances: dict[str, Any] | Unset = UNSET
        if not isinstance(self.allowances, Unset):
            allowances = self.allowances.to_dict()

        credit_balance_micros = self.credit_balance_micros

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "products": products,
                "from_plan": from_plan,
                "sellable": sellable,
                "external_allowance": external_allowance,
                "external_used": external_used,
            }
        )
        if external_remaining is not UNSET:
            field_dict["external_remaining"] = external_remaining
        if seo_basics_start_when_paid is not UNSET:
            field_dict["seo_basics_start_when_paid"] = seo_basics_start_when_paid
        if byo_seo_providers is not UNSET:
            field_dict["byo_seo_providers"] = byo_seo_providers
        if product_allowance is not UNSET:
            field_dict["product_allowance"] = product_allowance
        if mention_phrase_allowance is not UNSET:
            field_dict["mention_phrase_allowance"] = mention_phrase_allowance
        if mention_check_allowance is not UNSET:
            field_dict["mention_check_allowance"] = mention_check_allowance
        if mention_checks_used is not UNSET:
            field_dict["mention_checks_used"] = mention_checks_used
        if keyword_allowance is not UNSET:
            field_dict["keyword_allowance"] = keyword_allowance
        if versions_allowance is not UNSET:
            field_dict["versions_allowance"] = versions_allowance
        if rank_check_cadence is not UNSET:
            field_dict["rank_check_cadence"] = rank_check_cadence
        if allowances is not UNSET:
            field_dict["allowances"] = allowances
        if credit_balance_micros is not UNSET:
            field_dict["credit_balance_micros"] = credit_balance_micros

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_allowances import SeoAllowances  # noqa: PLC0415
        from ..models.visibility_plan_rank_check_cadence_type_0 import VisibilityPlanRankCheckCadenceType0  # noqa: PLC0415

        d = dict(src_dict)
        products = []
        _products = d.pop("products")
        for products_item_data in _products:
            products_item = VisibilityAuditKind(products_item_data)

            products.append(products_item)

        from_plan = []
        _from_plan = d.pop("from_plan")
        for from_plan_item_data in _from_plan:
            from_plan_item = VisibilityAuditKind(from_plan_item_data)

            from_plan.append(from_plan_item)

        sellable = []
        _sellable = d.pop("sellable")
        for sellable_item_data in _sellable:
            sellable_item = VisibilityAuditKind(sellable_item_data)

            sellable.append(sellable_item)

        external_allowance = d.pop("external_allowance")

        external_used = d.pop("external_used")

        external_remaining = d.pop("external_remaining", UNSET)

        seo_basics_start_when_paid = d.pop("seo_basics_start_when_paid", UNSET)

        byo_seo_providers = cast(list[str], d.pop("byo_seo_providers", UNSET))

        product_allowance = d.pop("product_allowance", UNSET)

        mention_phrase_allowance = d.pop("mention_phrase_allowance", UNSET)

        mention_check_allowance = d.pop("mention_check_allowance", UNSET)

        mention_checks_used = d.pop("mention_checks_used", UNSET)

        keyword_allowance = d.pop("keyword_allowance", UNSET)

        versions_allowance = d.pop("versions_allowance", UNSET)

        def _parse_rank_check_cadence(data: object) -> None | Unset | VisibilityPlanRankCheckCadenceType0:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                rank_check_cadence_type_0 = VisibilityPlanRankCheckCadenceType0.from_dict(data)

                return rank_check_cadence_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | VisibilityPlanRankCheckCadenceType0, data)

        rank_check_cadence = _parse_rank_check_cadence(d.pop("rank_check_cadence", UNSET))

        _allowances = d.pop("allowances", UNSET)
        allowances: SeoAllowances | Unset
        if isinstance(_allowances, Unset):
            allowances = UNSET
        else:
            allowances = SeoAllowances.from_dict(_allowances)

        credit_balance_micros = d.pop("credit_balance_micros", UNSET)

        visibility_plan = cls(
            products=products,
            from_plan=from_plan,
            sellable=sellable,
            external_allowance=external_allowance,
            external_used=external_used,
            external_remaining=external_remaining,
            seo_basics_start_when_paid=seo_basics_start_when_paid,
            byo_seo_providers=byo_seo_providers,
            product_allowance=product_allowance,
            mention_phrase_allowance=mention_phrase_allowance,
            mention_check_allowance=mention_check_allowance,
            mention_checks_used=mention_checks_used,
            keyword_allowance=keyword_allowance,
            versions_allowance=versions_allowance,
            rank_check_cadence=rank_check_cadence,
            allowances=allowances,
            credit_balance_micros=credit_balance_micros,
        )

        visibility_plan.additional_properties = d
        return visibility_plan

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
