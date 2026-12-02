from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.partner_capabilities_hosting_orders_resource_boosts_removal import (
    PartnerCapabilitiesHostingOrdersResourceBoostsRemoval,
)
from ..models.partner_capabilities_hosting_orders_resource_boosts_upgrade import (
    PartnerCapabilitiesHostingOrdersResourceBoostsUpgrade,
)

T = TypeVar("T", bound="PartnerCapabilitiesHostingOrdersResourceBoosts")


@_attrs_define
class PartnerCapabilitiesHostingOrdersResourceBoosts:
    """The performance-boost contract (`docs/866` §3). `codes` are the add-on codes to order — with the plan on
    `createPartnerHostingOrder` (the boost applies to the site that order creates, so `site` is required) or later on
    `createPartnerAddonOrder`. One level per order; a higher level replaces a lower one and credits the lower one's
    unused days as account credit; removal (`cancelPartnerBoost`) is effective at the end of the paid month with no
    refund; a trialing subscription is refused. `site_resources` and `cancel` say whether those routes are served,
    derived from the mounted routes.

        Attributes:
            version (int):
            codes (list[str]):
            levels (list[int]):
            one_per_order (bool):
            upgrade (PartnerCapabilitiesHostingOrdersResourceBoostsUpgrade):
            removal (PartnerCapabilitiesHostingOrdersResourceBoostsRemoval):
            site_resources (bool):
            cancel (bool):
            refusal_codes (list[str]):
            cancel_refusal_codes (list[str]): `cancelPartnerBoost` refusals: not_a_boost, not_owned, already_cancelled,
                already_ended.
    """

    version: int
    codes: list[str]
    levels: list[int]
    one_per_order: bool
    upgrade: PartnerCapabilitiesHostingOrdersResourceBoostsUpgrade
    removal: PartnerCapabilitiesHostingOrdersResourceBoostsRemoval
    site_resources: bool
    cancel: bool
    refusal_codes: list[str]
    cancel_refusal_codes: list[str]

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        codes = self.codes

        levels = self.levels

        one_per_order = self.one_per_order

        upgrade = self.upgrade.value

        removal = self.removal.value

        site_resources = self.site_resources

        cancel = self.cancel

        refusal_codes = self.refusal_codes

        cancel_refusal_codes = self.cancel_refusal_codes

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "version": version,
                "codes": codes,
                "levels": levels,
                "one_per_order": one_per_order,
                "upgrade": upgrade,
                "removal": removal,
                "site_resources": site_resources,
                "cancel": cancel,
                "refusal_codes": refusal_codes,
                "cancel_refusal_codes": cancel_refusal_codes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        version = d.pop("version")

        codes = cast(list[str], d.pop("codes"))

        levels = cast(list[int], d.pop("levels"))

        one_per_order = d.pop("one_per_order")

        upgrade = PartnerCapabilitiesHostingOrdersResourceBoostsUpgrade(d.pop("upgrade"))

        removal = PartnerCapabilitiesHostingOrdersResourceBoostsRemoval(d.pop("removal"))

        site_resources = d.pop("site_resources")

        cancel = d.pop("cancel")

        refusal_codes = cast(list[str], d.pop("refusal_codes"))

        cancel_refusal_codes = cast(list[str], d.pop("cancel_refusal_codes"))

        partner_capabilities_hosting_orders_resource_boosts = cls(
            version=version,
            codes=codes,
            levels=levels,
            one_per_order=one_per_order,
            upgrade=upgrade,
            removal=removal,
            site_resources=site_resources,
            cancel=cancel,
            refusal_codes=refusal_codes,
            cancel_refusal_codes=cancel_refusal_codes,
        )

        return partner_capabilities_hosting_orders_resource_boosts
