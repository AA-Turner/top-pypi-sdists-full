from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..models.site_lve_state_tier import SiteLveStateTier

if TYPE_CHECKING:
    from ..models.site_lve_state_history import SiteLveStateHistory
    from ..models.site_lve_state_ladder_item import SiteLveStateLadderItem
    from ..models.site_lve_state_limits_item import SiteLveStateLimitsItem
    from ..models.site_lve_state_upgrade import SiteLveStateUpgrade


T = TypeVar("T", bound="SiteLveState")


@_attrs_define
class SiteLveState:
    """The site's CloudLinux LVE resource tier — `docs/204` §7b. ⭐ `ep` is the limit that emits `508 Resource Limit Is
    Reached`, which is why this is on a customer screen at all: it converts "your server is broken" into "you hit your
    plan's limit, here is the upgrade".

        Attributes:
            upgrade (SiteLveStateUpgrade): What the customer can buy for this site (`docs/866` §3). The tier is the PLAN's
                rung — at least its product line's floor (D39: `growth` on every hosting line, `starter` on footprint-free),
                higher if the plan's price per site earns it, or an explicit `lve_tier` grant — raised N rungs by a level-N
                performance boost. `offers` lists every level that would lift THIS site higher than it runs today, and is EMPTY
                for a static site (served from disk, so no level would make it faster; an order for one is refused
                `boost_adds_nothing`); buying a higher level retires a lower one's charge. ⛔ No prices here: the panel reads
                each level's price from `GET /v1/extras` (`extra_code`) in the customer's own currency.
            tier (SiteLveStateTier):
            tier_label_key (str):
            limits (list[SiteLveStateLimitsItem]):
            history (SiteLveStateHistory): When this site was actually throttled, per limit, over the last 24 hours — the
                only part of this payload that says what HAPPENED rather than what is allowed.

                ⛔ `available: false` is a real answer and is NOT the same as "no faults". Prometheus returns an empty result for
                a query that matched nothing — a wrong account label, an exporter that is not being scraped, a retention gap —
                and rendering that as a flat zero line would tell a customer who is being throttled right now that their site is
                fine. `reason` says which silence it is (`metrics_unavailable`, `no_samples`).
            ladder (list[SiteLveStateLadderItem]): Every tier, so the panel can show what an upgrade buys.
    """

    upgrade: SiteLveStateUpgrade
    tier: SiteLveStateTier
    tier_label_key: str
    limits: list[SiteLveStateLimitsItem]
    history: SiteLveStateHistory
    ladder: list[SiteLveStateLadderItem]

    def to_dict(self) -> dict[str, Any]:
        upgrade = self.upgrade.to_dict()

        tier = self.tier.value

        tier_label_key = self.tier_label_key

        limits = []
        for limits_item_data in self.limits:
            limits_item = limits_item_data.to_dict()
            limits.append(limits_item)

        history = self.history.to_dict()

        ladder = []
        for ladder_item_data in self.ladder:
            ladder_item = ladder_item_data.to_dict()
            ladder.append(ladder_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "upgrade": upgrade,
                "tier": tier,
                "tier_label_key": tier_label_key,
                "limits": limits,
                "history": history,
                "ladder": ladder,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_lve_state_history import SiteLveStateHistory  # noqa: PLC0415
        from ..models.site_lve_state_ladder_item import SiteLveStateLadderItem  # noqa: PLC0415
        from ..models.site_lve_state_limits_item import SiteLveStateLimitsItem  # noqa: PLC0415
        from ..models.site_lve_state_upgrade import SiteLveStateUpgrade  # noqa: PLC0415

        d = dict(src_dict)
        upgrade = SiteLveStateUpgrade.from_dict(d.pop("upgrade"))

        tier = SiteLveStateTier(d.pop("tier"))

        tier_label_key = d.pop("tier_label_key")

        limits = []
        _limits = d.pop("limits")
        for limits_item_data in _limits:
            limits_item = SiteLveStateLimitsItem.from_dict(limits_item_data)

            limits.append(limits_item)

        history = SiteLveStateHistory.from_dict(d.pop("history"))

        ladder = []
        _ladder = d.pop("ladder")
        for ladder_item_data in _ladder:
            ladder_item = SiteLveStateLadderItem.from_dict(ladder_item_data)

            ladder.append(ladder_item)

        site_lve_state = cls(
            upgrade=upgrade,
            tier=tier,
            tier_label_key=tier_label_key,
            limits=limits,
            history=history,
            ladder=ladder,
        )

        return site_lve_state
