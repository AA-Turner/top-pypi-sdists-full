from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.partner_capabilities_hosting_orders_plans_item import PartnerCapabilitiesHostingOrdersPlansItem
    from ..models.partner_capabilities_hosting_orders_resource_boosts import (
        PartnerCapabilitiesHostingOrdersResourceBoosts,
    )
    from ..models.partner_capabilities_hosting_orders_subscriptions import PartnerCapabilitiesHostingOrdersSubscriptions
    from ..models.partner_capabilities_hosting_orders_term_discount_bps import (
        PartnerCapabilitiesHostingOrdersTermDiscountBps,
    )
    from ..models.partner_capabilities_hosting_orders_trial import PartnerCapabilitiesHostingOrdersTrial


T = TypeVar("T", bound="PartnerCapabilitiesHostingOrders")


@_attrs_define
class PartnerCapabilitiesHostingOrders:
    """
    Attributes:
        trial (PartnerCapabilitiesHostingOrdersTrial): The card-free trial on `createPartnerHostingOrder` (`trial:
            true`). Every value is derived.
        resource_boosts (PartnerCapabilitiesHostingOrdersResourceBoosts): The performance-boost contract (`docs/866`
            §3). `codes` are the add-on codes to order — with the plan on `createPartnerHostingOrder` (the boost applies to
            the site that order creates, so `site` is required) or later on `createPartnerAddonOrder`. One level per order;
            a higher level replaces a lower one and credits the lower one's unused days as account credit; removal
            (`cancelPartnerBoost`) is effective at the end of the paid month with no refund; a trialing subscription is
            refused. `site_resources` and `cancel` say whether those routes are served, derived from the mounted routes.
        addon_orders (bool): Whether `createPartnerAddonOrder` is served. Derived from the mounted route, never typed.
        addon_order_refusal_codes (list[str]): Every `details[0].code` an add-on order can be refused with.
        version (int): The hosting-order contract in force. `4` added `purchase_id` / `purchase_status` to every
            hosting-order line, so an add-on bought inside a hosting order reports its delivery the way an add-on order's
            line does. `5` added the card-free trial (`trial` on the request and the order, and the `trial` block here). `6`
            added performance boosts (`resource_boosts`), the boost refusal codes (`boost_one_level`, `boost_needs_site`,
            `boost_adds_nothing`, `boost_on_trial`) and `getPartnerSiteResources` / `cancelPartnerBoost`. `7` (ADR 0036): a
            customer may hold any number of plan subscriptions and no order cancels another implicitly;
            `replaces_subscription_id` on the request and the `subscriptions` block here.
        subscriptions (PartnerCapabilitiesHostingOrdersSubscriptions): ADR 0036 (owner ruling 2026-09-28). `multiple`: a
            customer may hold ANY number of plan subscriptions, on any product line, several on the same line included, and
            a paid hosting order ADDS a plan — it never cancels or supersedes another. `replaces_subscription_id`: an order
            may name the ONE live plan subscription it replaces (an upgrade or downgrade on the same product line); exactly
            that one is cancelled when the order is fulfilled and its sites move onto the new plan. `replace_refusal_codes`
            are the `details[0].code` values that field can be refused with.
        terms (list[int]):
        term_discount_bps (PartnerCapabilitiesHostingOrdersTermDiscountBps): Basis points off the TOTAL, by term in
            months, e.g. 3 -> 500. The 12-month entry (1666) is derived: owner D28 (2026-10-06) sells every year at exactly
            ten months, and the charge is monthly x 10, never this rate applied.
        refuses_unfulfillable (bool):
        region (bool):
        refusal_codes (list[str]):
        plans (list[PartnerCapabilitiesHostingOrdersPlansItem]):
    """

    trial: PartnerCapabilitiesHostingOrdersTrial
    resource_boosts: PartnerCapabilitiesHostingOrdersResourceBoosts
    addon_orders: bool
    addon_order_refusal_codes: list[str]
    version: int
    subscriptions: PartnerCapabilitiesHostingOrdersSubscriptions
    terms: list[int]
    term_discount_bps: PartnerCapabilitiesHostingOrdersTermDiscountBps
    refuses_unfulfillable: bool
    region: bool
    refusal_codes: list[str]
    plans: list[PartnerCapabilitiesHostingOrdersPlansItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        trial = self.trial.to_dict()

        resource_boosts = self.resource_boosts.to_dict()

        addon_orders = self.addon_orders

        addon_order_refusal_codes = self.addon_order_refusal_codes

        version = self.version

        subscriptions = self.subscriptions.to_dict()

        terms = self.terms

        term_discount_bps = self.term_discount_bps.to_dict()

        refuses_unfulfillable = self.refuses_unfulfillable

        region = self.region

        refusal_codes = self.refusal_codes

        plans = []
        for plans_item_data in self.plans:
            plans_item = plans_item_data.to_dict()
            plans.append(plans_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "trial": trial,
                "resource_boosts": resource_boosts,
                "addon_orders": addon_orders,
                "addon_order_refusal_codes": addon_order_refusal_codes,
                "version": version,
                "subscriptions": subscriptions,
                "terms": terms,
                "term_discount_bps": term_discount_bps,
                "refuses_unfulfillable": refuses_unfulfillable,
                "region": region,
                "refusal_codes": refusal_codes,
                "plans": plans,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.partner_capabilities_hosting_orders_plans_item import PartnerCapabilitiesHostingOrdersPlansItem  # noqa: PLC0415
        from ..models.partner_capabilities_hosting_orders_resource_boosts import (
            PartnerCapabilitiesHostingOrdersResourceBoosts,  # noqa: PLC0415
        )
        from ..models.partner_capabilities_hosting_orders_subscriptions import (
            PartnerCapabilitiesHostingOrdersSubscriptions,  # noqa: PLC0415
        )
        from ..models.partner_capabilities_hosting_orders_term_discount_bps import (
            PartnerCapabilitiesHostingOrdersTermDiscountBps,  # noqa: PLC0415
        )
        from ..models.partner_capabilities_hosting_orders_trial import PartnerCapabilitiesHostingOrdersTrial  # noqa: PLC0415

        d = dict(src_dict)
        trial = PartnerCapabilitiesHostingOrdersTrial.from_dict(d.pop("trial"))

        resource_boosts = PartnerCapabilitiesHostingOrdersResourceBoosts.from_dict(d.pop("resource_boosts"))

        addon_orders = d.pop("addon_orders")

        addon_order_refusal_codes = cast(list[str], d.pop("addon_order_refusal_codes"))

        version = d.pop("version")

        subscriptions = PartnerCapabilitiesHostingOrdersSubscriptions.from_dict(d.pop("subscriptions"))

        terms = cast(list[int], d.pop("terms"))

        term_discount_bps = PartnerCapabilitiesHostingOrdersTermDiscountBps.from_dict(d.pop("term_discount_bps"))

        refuses_unfulfillable = d.pop("refuses_unfulfillable")

        region = d.pop("region")

        refusal_codes = cast(list[str], d.pop("refusal_codes"))

        plans = []
        _plans = d.pop("plans")
        for plans_item_data in _plans:
            plans_item = PartnerCapabilitiesHostingOrdersPlansItem.from_dict(plans_item_data)

            plans.append(plans_item)

        partner_capabilities_hosting_orders = cls(
            trial=trial,
            resource_boosts=resource_boosts,
            addon_orders=addon_orders,
            addon_order_refusal_codes=addon_order_refusal_codes,
            version=version,
            subscriptions=subscriptions,
            terms=terms,
            term_discount_bps=term_discount_bps,
            refuses_unfulfillable=refuses_unfulfillable,
            region=region,
            refusal_codes=refusal_codes,
            plans=plans,
        )

        partner_capabilities_hosting_orders.additional_properties = d
        return partner_capabilities_hosting_orders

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
