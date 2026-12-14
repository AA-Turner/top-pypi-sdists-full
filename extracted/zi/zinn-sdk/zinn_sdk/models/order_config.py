from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.order_config_included_domain_intervals_item import OrderConfigIncludedDomainIntervalsItem
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.order_addon import OrderAddon
    from ..models.order_prepaid_term import OrderPrepaidTerm
    from ..models.order_region import OrderRegion
    from ..models.order_spec_item import OrderSpecItem
    from ..models.order_term import OrderTerm


T = TypeVar("T", bound="OrderConfig")


@_attrs_define
class OrderConfig:
    """
    Attributes:
        plan_code (str):
        plan_name (str):
        plan_id (str): The plan's stable identity — what a URL or an analytics event refers to.
        plan_version_id (str): The **purchasable** identifier: what a `hosting_plan` cart line pins. Not `plan_id` — a
            price change mints a new version rather than mutating the sold one, so this value changes and `plan_id` does
            not.
        plan_version (int):
        product_line (str):
        product_line_name (str): The line's display name from the engine's one source table, so a client never has to
            render a raw code to a customer.
        currency (str): What everything on this payload is priced in. It may **differ** from the currency asked for: a
            currency with no derived price row yet falls back to USD and says so here rather than labelling an unconverted
            number with the requested symbol.
        terms (list[OrderTerm]): Cheapest per month first, which is what `default_interval` names.
        default_interval (str): The cadence to select on first render — **derived** as the cheapest per month rather
            than typed beside the price table. A typed default is a comment that happens to run: correct only until somebody
            edits a price.
        trial_days (int | None): The free trial this plan offers, or `null` for none. A trial takes no card and starts
            immediately, so the button beneath the configuration has to say "start trial" rather than "pay".
        included_domains (int): How many domain registrations the plan includes free — the "use the free domain this
            plan includes" branch. `0` is the common case: render that branch only when the allowance is real, or the page
            advertises something checkout will charge for.

            Only the FIRST year is covered however long the registration term.
        included_domain_tlds (list[str]): Which extensions the free registration may be spent on. An allow-list: empty
            means NO extension is eligible (the engine never reads empty as "any").
        included_domain_intervals (list[OrderConfigIncludedDomainIntervalsItem]): The billing terms on which
            `included_domains` is actually granted. ⚖️ Owner ruling 2026-11-16 (P1-100): the free first-year domain comes
            with a YEARLY plan only, so this is `[annual]` when `included_domains` is non-zero and `[]` otherwise. A page
            showing the monthly term renders "pay yearly and get a free domain" instead of the free-domain branch; a monthly
            basket line grants no free domain.
        domain_term_years (list[int]):
        regions (list[OrderRegion]): The data centres a site on this plan may be created in. **Empty is a real answer**
            — the Footprint-Free line offers no region by owner ruling, because a PBN customer is deliberately not asked
            where their sites live. Render no section rather than an empty picker.
        spec (list[OrderSpecItem]): The read-only "what is included" panel, ordered for display. Not a filtered allow-
            list: every resolved entitlement appears, so a capability added to the catalogue tomorrow is described without
            anybody editing a client.
        addons (list[OrderAddon]): The services offered **on this product line** and deliverable today — a PBN addon
            never appears on a mainstream plan, and an addon whose fulfilment handler has been withdrawn never appears at
            all.
        prepaid_terms (list[OrderPrepaidTerm]): SEOUPFRONT: how an SEO services package may be paid, monthly (`months:
            1`) or its upfront term (the version's `seo_upfront_months` grant), each priced by the engine for THIS buyer
            (hosted-with-us discount included), so the picker shows what the basket charges. Send the chosen `months` as
            `CartLineCreate.prepaid_term_months`. Empty on every other plan: render no picker.
        trial_requires_card (bool | Unset): True when this plan's trial starts only with a verified card on file (NOT
            charged); a guest basket refuses such a trial (422). ⚖️ 2026-11-20 (NOCARD, DAY-0508): no hosting plan sets it
            any more. Developer Hosting's trial starts with no card (migration `billing/0131`); its page still sends the
            visitor to the app's trial start to pick a stack (sign up, start), with no card step. Default: False.
        hosting_discount_percent (int | Unset): the percent ALREADY taken off every `terms` amount because the signed-in
            buyer's org holds a live plan on another line (hosting, SEO Autopilot). Set only on a paid Zinn® Social plan on
            the signed-in route; `0` everywhere else (anonymous, other lines, free plans). The `terms` figures use the
            cart's own integer arithmetic (amount - amount x bps // 10000), so the checkout prints what the order charges.
            Default: 0.
    """

    plan_code: str
    plan_name: str
    plan_id: str
    plan_version_id: str
    plan_version: int
    product_line: str
    product_line_name: str
    currency: str
    terms: list[OrderTerm]
    default_interval: str
    trial_days: int | None
    included_domains: int
    included_domain_tlds: list[str]
    included_domain_intervals: list[OrderConfigIncludedDomainIntervalsItem]
    domain_term_years: list[int]
    regions: list[OrderRegion]
    spec: list[OrderSpecItem]
    addons: list[OrderAddon]
    prepaid_terms: list[OrderPrepaidTerm]
    trial_requires_card: bool | Unset = False
    hosting_discount_percent: int | Unset = 0
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        plan_code = self.plan_code

        plan_name = self.plan_name

        plan_id = self.plan_id

        plan_version_id = self.plan_version_id

        plan_version = self.plan_version

        product_line = self.product_line

        product_line_name = self.product_line_name

        currency = self.currency

        terms = []
        for terms_item_data in self.terms:
            terms_item = terms_item_data.to_dict()
            terms.append(terms_item)

        default_interval = self.default_interval

        trial_days: int | None
        trial_days = self.trial_days

        included_domains = self.included_domains

        included_domain_tlds = self.included_domain_tlds

        included_domain_intervals = []
        for included_domain_intervals_item_data in self.included_domain_intervals:
            included_domain_intervals_item = included_domain_intervals_item_data.value
            included_domain_intervals.append(included_domain_intervals_item)

        domain_term_years = self.domain_term_years

        regions = []
        for regions_item_data in self.regions:
            regions_item = regions_item_data.to_dict()
            regions.append(regions_item)

        spec = []
        for spec_item_data in self.spec:
            spec_item = spec_item_data.to_dict()
            spec.append(spec_item)

        addons = []
        for addons_item_data in self.addons:
            addons_item = addons_item_data.to_dict()
            addons.append(addons_item)

        prepaid_terms = []
        for prepaid_terms_item_data in self.prepaid_terms:
            prepaid_terms_item = prepaid_terms_item_data.to_dict()
            prepaid_terms.append(prepaid_terms_item)

        trial_requires_card = self.trial_requires_card

        hosting_discount_percent = self.hosting_discount_percent

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "plan_code": plan_code,
                "plan_name": plan_name,
                "plan_id": plan_id,
                "plan_version_id": plan_version_id,
                "plan_version": plan_version,
                "product_line": product_line,
                "product_line_name": product_line_name,
                "currency": currency,
                "terms": terms,
                "default_interval": default_interval,
                "trial_days": trial_days,
                "included_domains": included_domains,
                "included_domain_tlds": included_domain_tlds,
                "included_domain_intervals": included_domain_intervals,
                "domain_term_years": domain_term_years,
                "regions": regions,
                "spec": spec,
                "addons": addons,
                "prepaid_terms": prepaid_terms,
            }
        )
        if trial_requires_card is not UNSET:
            field_dict["trial_requires_card"] = trial_requires_card
        if hosting_discount_percent is not UNSET:
            field_dict["hosting_discount_percent"] = hosting_discount_percent

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.order_addon import OrderAddon  # noqa: PLC0415
        from ..models.order_prepaid_term import OrderPrepaidTerm  # noqa: PLC0415
        from ..models.order_region import OrderRegion  # noqa: PLC0415
        from ..models.order_spec_item import OrderSpecItem  # noqa: PLC0415
        from ..models.order_term import OrderTerm  # noqa: PLC0415

        d = dict(src_dict)
        plan_code = d.pop("plan_code")

        plan_name = d.pop("plan_name")

        plan_id = d.pop("plan_id")

        plan_version_id = d.pop("plan_version_id")

        plan_version = d.pop("plan_version")

        product_line = d.pop("product_line")

        product_line_name = d.pop("product_line_name")

        currency = d.pop("currency")

        terms = []
        _terms = d.pop("terms")
        for terms_item_data in _terms:
            terms_item = OrderTerm.from_dict(terms_item_data)

            terms.append(terms_item)

        default_interval = d.pop("default_interval")

        def _parse_trial_days(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        trial_days = _parse_trial_days(d.pop("trial_days"))

        included_domains = d.pop("included_domains")

        included_domain_tlds = cast(list[str], d.pop("included_domain_tlds"))

        included_domain_intervals = []
        _included_domain_intervals = d.pop("included_domain_intervals")
        for included_domain_intervals_item_data in _included_domain_intervals:
            included_domain_intervals_item = OrderConfigIncludedDomainIntervalsItem(included_domain_intervals_item_data)

            included_domain_intervals.append(included_domain_intervals_item)

        domain_term_years = cast(list[int], d.pop("domain_term_years"))

        regions = []
        _regions = d.pop("regions")
        for regions_item_data in _regions:
            regions_item = OrderRegion.from_dict(regions_item_data)

            regions.append(regions_item)

        spec = []
        _spec = d.pop("spec")
        for spec_item_data in _spec:
            spec_item = OrderSpecItem.from_dict(spec_item_data)

            spec.append(spec_item)

        addons = []
        _addons = d.pop("addons")
        for addons_item_data in _addons:
            addons_item = OrderAddon.from_dict(addons_item_data)

            addons.append(addons_item)

        prepaid_terms = []
        _prepaid_terms = d.pop("prepaid_terms")
        for prepaid_terms_item_data in _prepaid_terms:
            prepaid_terms_item = OrderPrepaidTerm.from_dict(prepaid_terms_item_data)

            prepaid_terms.append(prepaid_terms_item)

        trial_requires_card = d.pop("trial_requires_card", UNSET)

        hosting_discount_percent = d.pop("hosting_discount_percent", UNSET)

        order_config = cls(
            plan_code=plan_code,
            plan_name=plan_name,
            plan_id=plan_id,
            plan_version_id=plan_version_id,
            plan_version=plan_version,
            product_line=product_line,
            product_line_name=product_line_name,
            currency=currency,
            terms=terms,
            default_interval=default_interval,
            trial_days=trial_days,
            included_domains=included_domains,
            included_domain_tlds=included_domain_tlds,
            included_domain_intervals=included_domain_intervals,
            domain_term_years=domain_term_years,
            regions=regions,
            spec=spec,
            addons=addons,
            prepaid_terms=prepaid_terms,
            trial_requires_card=trial_requires_card,
            hosting_discount_percent=hosting_discount_percent,
        )

        order_config.additional_properties = d
        return order_config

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
