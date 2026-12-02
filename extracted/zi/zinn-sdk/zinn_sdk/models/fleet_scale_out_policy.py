from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="FleetScaleOutPolicy")


@_attrs_define
class FleetScaleOutPolicy:
    """One pool's automatic scale-out limits, plus the live numbers they are judged against (ADR 0024). `configured: false`
    means no policy row exists yet and the values shown are the defaults it would get.

        Attributes:
            pool (str):
            configured (bool): Whether a policy row exists for this pool.
            auto_add_hosts (bool): Whether this policy may buy a server by itself: the owner's switch AND a real server
                template. False on every pool (owner decision 2026-11-16, P6b-003): a pool short of room raises an urgent alert
                with what to do and adds nothing.
            enabled (bool): Armed. Defaults to false - creating a policy is not the same act as arming it.
            trigger_at_pct (int): Scale out when the pool is this percent full or more. 0 = no trigger. A PERCENTAGE, not a
                count of free slots — an absolute figure means something different every time the fleet changes size.
            warn_at_pct (list[int]): Percentages that raise a WARNING before the trigger acts, ascending. Each warning re-
                checks the licence seats for the next box and names what is missing, because a seat is bought by a human and
                cannot be automated.
            utilisation_pct (int): How full this pool is right now
            stage (int): The warning ladder: 0 healthy, 1..n a warning level passed, n+1 at or over the trigger.
            licence_short (bool): The NEXT box for this pool has no free licence seat. Raised early, while there is still
                time to buy one — distinct from being blocked.
            max_hosts (int): The hard ceiling. Counted over declared workers PLUS live requests, so a run cannot buy a
                second box while the first is still being built.
            cooldown_minutes (int): Minutes after a request is RAISED before another may be. Raised, not landed - a request
                that never lands would otherwise never restart the clock.
            fuse_after (int): Consecutive rolled-back automatic requests after which the policy disables itself and alerts.
            consecutive_failures (int): The current streak
            server_type (str): The size automatic scale-out buys, e.g. `cx33`. Blank = Terraform's default. Present so the
                unattended sweep, the one-click button and the full add-server form all build the SAME box — a size on some of
                those paths and not others leaves the unattended one quietly buying the default for ever, and that is the path
                nobody watches.
            hostname_prefix (str): Automatic hostnames are prefix-N, N being the lowest free integer. Must match the key
                style in infra/fleet-dev's workers map.
            region (str):
            driver (str):
            web_server (str):
            capacity (int): Sites a new box may hold. 0 refuses to act - placement cannot see a box with no capacity.
            product_lines (list[str]):
            spare_capacity (int): Live spare placeable capacity for this pool
            hosts (int): Live count of declared workers plus live add-server requests for this pool.
            min_free_slots (int): ABSOLUTE floor of free slots below which the pool is due for another box, whatever the
                percentage says. 0 = no floor. Needed because a percentage buys lead time proportional to pool size: at
                trigger_at_pct 95 a 16-slot pool reaches its trigger only at 16/16, since round(15*100/16) = 94.
            slots_short (bool): The engine's verdict that free slots have fallen below the floor — read this rather than
                recomputing spare_capacity < min_free_slots, which would be a second copy of the predicate free to drift from
                the alert.
            recommended_min_free_slots (int): The floor the scale-out sweep applies: ceil(provisioning lead days x the
                higher of the 30-day and 7-day arrivals per day). Derived from real site history, never typed.
            arrivals_per_day (float): Sites created into this pool per day over the trailing 30 days. The window is the
                denominator, not the span between the first and last arrival.
            days_of_headroom (float | None): spare_capacity / arrivals_per_day. NULL when the pool has no arrivals — a pool
                nothing is sold into has unbounded headroom, and rendering 0 for it would be the most alarming spelling of the
                calmest state.
            declared_hosts (int): Workers declared in this pool in ANY status, including down and draining. Read WITH
                placeable_hosts: spare_capacity = 0 has three causes with opposite remedies and the number alone reads the same
                in all three.
            placeable_hosts (int): Workers in this pool placement would actually consider. 0 free with placeable_hosts > 0
                means FULL (add capacity); with placeable_hosts = 0 and declared_hosts > 0 the boxes are down (buying more fixes
                nothing); with declared_hosts = 0 the pool was never built.
            last_outcome (str): What the last sweep decided. A record for humans - every alert is computed live from
                capacity instead.
            last_reason (str):
            last_evaluated_at (datetime.datetime | None):
            last_triggered_at (datetime.datetime | None):
    """

    pool: str
    configured: bool
    auto_add_hosts: bool
    enabled: bool
    trigger_at_pct: int
    warn_at_pct: list[int]
    utilisation_pct: int
    stage: int
    licence_short: bool
    max_hosts: int
    cooldown_minutes: int
    fuse_after: int
    consecutive_failures: int
    server_type: str
    hostname_prefix: str
    region: str
    driver: str
    web_server: str
    capacity: int
    product_lines: list[str]
    spare_capacity: int
    hosts: int
    min_free_slots: int
    slots_short: bool
    recommended_min_free_slots: int
    arrivals_per_day: float
    days_of_headroom: float | None
    declared_hosts: int
    placeable_hosts: int
    last_outcome: str
    last_reason: str
    last_evaluated_at: datetime.datetime | None
    last_triggered_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        pool = self.pool

        configured = self.configured

        auto_add_hosts = self.auto_add_hosts

        enabled = self.enabled

        trigger_at_pct = self.trigger_at_pct

        warn_at_pct = self.warn_at_pct

        utilisation_pct = self.utilisation_pct

        stage = self.stage

        licence_short = self.licence_short

        max_hosts = self.max_hosts

        cooldown_minutes = self.cooldown_minutes

        fuse_after = self.fuse_after

        consecutive_failures = self.consecutive_failures

        server_type = self.server_type

        hostname_prefix = self.hostname_prefix

        region = self.region

        driver = self.driver

        web_server = self.web_server

        capacity = self.capacity

        product_lines = self.product_lines

        spare_capacity = self.spare_capacity

        hosts = self.hosts

        min_free_slots = self.min_free_slots

        slots_short = self.slots_short

        recommended_min_free_slots = self.recommended_min_free_slots

        arrivals_per_day = self.arrivals_per_day

        days_of_headroom: float | None
        days_of_headroom = self.days_of_headroom

        declared_hosts = self.declared_hosts

        placeable_hosts = self.placeable_hosts

        last_outcome = self.last_outcome

        last_reason = self.last_reason

        last_evaluated_at: None | str
        if isinstance(self.last_evaluated_at, datetime.datetime):
            last_evaluated_at = self.last_evaluated_at.isoformat()
        else:
            last_evaluated_at = self.last_evaluated_at

        last_triggered_at: None | str
        if isinstance(self.last_triggered_at, datetime.datetime):
            last_triggered_at = self.last_triggered_at.isoformat()
        else:
            last_triggered_at = self.last_triggered_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "pool": pool,
                "configured": configured,
                "auto_add_hosts": auto_add_hosts,
                "enabled": enabled,
                "trigger_at_pct": trigger_at_pct,
                "warn_at_pct": warn_at_pct,
                "utilisation_pct": utilisation_pct,
                "stage": stage,
                "licence_short": licence_short,
                "max_hosts": max_hosts,
                "cooldown_minutes": cooldown_minutes,
                "fuse_after": fuse_after,
                "consecutive_failures": consecutive_failures,
                "server_type": server_type,
                "hostname_prefix": hostname_prefix,
                "region": region,
                "driver": driver,
                "web_server": web_server,
                "capacity": capacity,
                "product_lines": product_lines,
                "spare_capacity": spare_capacity,
                "hosts": hosts,
                "min_free_slots": min_free_slots,
                "slots_short": slots_short,
                "recommended_min_free_slots": recommended_min_free_slots,
                "arrivals_per_day": arrivals_per_day,
                "days_of_headroom": days_of_headroom,
                "declared_hosts": declared_hosts,
                "placeable_hosts": placeable_hosts,
                "last_outcome": last_outcome,
                "last_reason": last_reason,
                "last_evaluated_at": last_evaluated_at,
                "last_triggered_at": last_triggered_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        pool = d.pop("pool")

        configured = d.pop("configured")

        auto_add_hosts = d.pop("auto_add_hosts")

        enabled = d.pop("enabled")

        trigger_at_pct = d.pop("trigger_at_pct")

        warn_at_pct = cast(list[int], d.pop("warn_at_pct"))

        utilisation_pct = d.pop("utilisation_pct")

        stage = d.pop("stage")

        licence_short = d.pop("licence_short")

        max_hosts = d.pop("max_hosts")

        cooldown_minutes = d.pop("cooldown_minutes")

        fuse_after = d.pop("fuse_after")

        consecutive_failures = d.pop("consecutive_failures")

        server_type = d.pop("server_type")

        hostname_prefix = d.pop("hostname_prefix")

        region = d.pop("region")

        driver = d.pop("driver")

        web_server = d.pop("web_server")

        capacity = d.pop("capacity")

        product_lines = cast(list[str], d.pop("product_lines"))

        spare_capacity = d.pop("spare_capacity")

        hosts = d.pop("hosts")

        min_free_slots = d.pop("min_free_slots")

        slots_short = d.pop("slots_short")

        recommended_min_free_slots = d.pop("recommended_min_free_slots")

        arrivals_per_day = d.pop("arrivals_per_day")

        def _parse_days_of_headroom(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        days_of_headroom = _parse_days_of_headroom(d.pop("days_of_headroom"))

        declared_hosts = d.pop("declared_hosts")

        placeable_hosts = d.pop("placeable_hosts")

        last_outcome = d.pop("last_outcome")

        last_reason = d.pop("last_reason")

        def _parse_last_evaluated_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_evaluated_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_evaluated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_evaluated_at = _parse_last_evaluated_at(d.pop("last_evaluated_at"))

        def _parse_last_triggered_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_triggered_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_triggered_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_triggered_at = _parse_last_triggered_at(d.pop("last_triggered_at"))

        fleet_scale_out_policy = cls(
            pool=pool,
            configured=configured,
            auto_add_hosts=auto_add_hosts,
            enabled=enabled,
            trigger_at_pct=trigger_at_pct,
            warn_at_pct=warn_at_pct,
            utilisation_pct=utilisation_pct,
            stage=stage,
            licence_short=licence_short,
            max_hosts=max_hosts,
            cooldown_minutes=cooldown_minutes,
            fuse_after=fuse_after,
            consecutive_failures=consecutive_failures,
            server_type=server_type,
            hostname_prefix=hostname_prefix,
            region=region,
            driver=driver,
            web_server=web_server,
            capacity=capacity,
            product_lines=product_lines,
            spare_capacity=spare_capacity,
            hosts=hosts,
            min_free_slots=min_free_slots,
            slots_short=slots_short,
            recommended_min_free_slots=recommended_min_free_slots,
            arrivals_per_day=arrivals_per_day,
            days_of_headroom=days_of_headroom,
            declared_hosts=declared_hosts,
            placeable_hosts=placeable_hosts,
            last_outcome=last_outcome,
            last_reason=last_reason,
            last_evaluated_at=last_evaluated_at,
            last_triggered_at=last_triggered_at,
        )

        fleet_scale_out_policy.additional_properties = d
        return fleet_scale_out_policy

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
