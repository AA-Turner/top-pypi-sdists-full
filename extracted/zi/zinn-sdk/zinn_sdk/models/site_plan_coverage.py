from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.site_plan_coverage_site import SitePlanCoverageSite


T = TypeVar("T", bound="SitePlanCoverage")


@_attrs_define
class SitePlanCoverage:
    """What a plan covers — the sites drawing on it and the room left.

    ⛔ `slots_total` and `slots_free` are nullable, and null is **never** an allowance of zero. Never draw a meter
    against a null and never substitute `0` — treating an unknown allowance as zero is what put `141 of 0 used` on a
    customer's plan page.

    ⛔⛔ And a null has **two** meanings, which `slots_unlimited` separates: with it `false` the plan states no site limit
    and the ceiling is unknown; with it `true` there is no ceiling at all. Rendering one sentence for both is the same
    §2.44 defect one field over. A `slots_total` of **0** is a real ceiling, not an unknown — `boards_*` and
    `managed_database` plans entitle no hosting sites deliberately.

        Attributes:
            sites (list[SitePlanCoverageSite]): Every site the governing subscription entitles, in a stable order. Scoped to
                sites that actually hold entitlements — a `failed`, `deleting` or `deleted` row holds no package and is
                excluded, because failed rows accumulate for ever and a count including them decays upward every month.
            slots_total (int | None): The plan's `max_sites`, or null when it states none.
            slots_used (int): Sites drawing on the plan. Always a real count.
            slots_free (int | None): Room left, or null when there is no stated allowance to have room in.
            slots_unlimited (bool): True when the plan sells **unlimited** sites. ⛔ A THIRD state, not a synonym for a null
                `slots_total`: `slots_total: null, slots_unlimited: false` means *the plan states no site limit and we do not
                know the ceiling*, while `slots_total: null, slots_unlimited: true` means *there is no ceiling*. Those are
                different sentences a customer acts on differently. Neither draws a meter.
            hosts_sites (bool): False when the subscription's product line hosts no sites at all (a Zinn® Ads plan): no
                purchasable plan on that line grants a site slot, this plan grants none and no site draws on it. The client then
                shows neither the slot line nor the boost-one-site door, which are hosting copy. Decided from the line's own
                catalogue, never a plan or line code; true on every hosting plan.
    """

    sites: list[SitePlanCoverageSite]
    slots_total: int | None
    slots_used: int
    slots_free: int | None
    slots_unlimited: bool
    hosts_sites: bool

    def to_dict(self) -> dict[str, Any]:
        sites = []
        for sites_item_data in self.sites:
            sites_item = sites_item_data.to_dict()
            sites.append(sites_item)

        slots_total: int | None
        slots_total = self.slots_total

        slots_used = self.slots_used

        slots_free: int | None
        slots_free = self.slots_free

        slots_unlimited = self.slots_unlimited

        hosts_sites = self.hosts_sites

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "sites": sites,
                "slots_total": slots_total,
                "slots_used": slots_used,
                "slots_free": slots_free,
                "slots_unlimited": slots_unlimited,
                "hosts_sites": hosts_sites,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_plan_coverage_site import SitePlanCoverageSite  # noqa: PLC0415

        d = dict(src_dict)
        sites = []
        _sites = d.pop("sites")
        for sites_item_data in _sites:
            sites_item = SitePlanCoverageSite.from_dict(sites_item_data)

            sites.append(sites_item)

        def _parse_slots_total(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        slots_total = _parse_slots_total(d.pop("slots_total"))

        slots_used = d.pop("slots_used")

        def _parse_slots_free(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        slots_free = _parse_slots_free(d.pop("slots_free"))

        slots_unlimited = d.pop("slots_unlimited")

        hosts_sites = d.pop("hosts_sites")

        site_plan_coverage = cls(
            sites=sites,
            slots_total=slots_total,
            slots_used=slots_used,
            slots_free=slots_free,
            slots_unlimited=slots_unlimited,
            hosts_sites=hosts_sites,
        )

        return site_plan_coverage
