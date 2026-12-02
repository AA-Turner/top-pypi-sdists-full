from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="FleetScaleOutPolicyUpdate")


@_attrs_define
class FleetScaleOutPolicyUpdate:
    """The limits on unattended spending for one pool. Every field is a money bound.

    Attributes:
        enabled (bool):
        trigger_at_pct (int): 1-99. 0 would mean 'scale out when empty' and 100 'scale out once already unsellable' —
            switch a pool off with `enabled` instead.
        max_hosts (int): Minimum 1: zero is not 'no scaling', it is a policy that can never act while reading armed. Use
            enabled.
        cooldown_minutes (int):
        fuse_after (int):
        capacity (int):
        warn_at_pct (list[int] | Unset):
        hostname_prefix (str | Unset):
        region (str | Unset):
        server_type (str | Unset):
        driver (str | Unset):
        web_server (str | Unset):
        min_free_slots (int | Unset): 0 IS legal and means 'no floor', unlike trigger_at_pct — the field is inert by
            default so no existing pool's spending behaviour changed when it was added. OMIT it to leave the stored value
            alone; an older console that always sent 0 would silently disarm the lead-time alarm.
        product_lines (list[str] | Unset):
    """

    enabled: bool
    trigger_at_pct: int
    max_hosts: int
    cooldown_minutes: int
    fuse_after: int
    capacity: int
    warn_at_pct: list[int] | Unset = UNSET
    hostname_prefix: str | Unset = UNSET
    region: str | Unset = UNSET
    server_type: str | Unset = UNSET
    driver: str | Unset = UNSET
    web_server: str | Unset = UNSET
    min_free_slots: int | Unset = UNSET
    product_lines: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        trigger_at_pct = self.trigger_at_pct

        max_hosts = self.max_hosts

        cooldown_minutes = self.cooldown_minutes

        fuse_after = self.fuse_after

        capacity = self.capacity

        warn_at_pct: list[int] | Unset = UNSET
        if not isinstance(self.warn_at_pct, Unset):
            warn_at_pct = self.warn_at_pct

        hostname_prefix = self.hostname_prefix

        region = self.region

        server_type = self.server_type

        driver = self.driver

        web_server = self.web_server

        min_free_slots = self.min_free_slots

        product_lines: list[str] | Unset = UNSET
        if not isinstance(self.product_lines, Unset):
            product_lines = self.product_lines

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "enabled": enabled,
                "trigger_at_pct": trigger_at_pct,
                "max_hosts": max_hosts,
                "cooldown_minutes": cooldown_minutes,
                "fuse_after": fuse_after,
                "capacity": capacity,
            }
        )
        if warn_at_pct is not UNSET:
            field_dict["warn_at_pct"] = warn_at_pct
        if hostname_prefix is not UNSET:
            field_dict["hostname_prefix"] = hostname_prefix
        if region is not UNSET:
            field_dict["region"] = region
        if server_type is not UNSET:
            field_dict["server_type"] = server_type
        if driver is not UNSET:
            field_dict["driver"] = driver
        if web_server is not UNSET:
            field_dict["web_server"] = web_server
        if min_free_slots is not UNSET:
            field_dict["min_free_slots"] = min_free_slots
        if product_lines is not UNSET:
            field_dict["product_lines"] = product_lines

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled")

        trigger_at_pct = d.pop("trigger_at_pct")

        max_hosts = d.pop("max_hosts")

        cooldown_minutes = d.pop("cooldown_minutes")

        fuse_after = d.pop("fuse_after")

        capacity = d.pop("capacity")

        warn_at_pct = cast(list[int], d.pop("warn_at_pct", UNSET))

        hostname_prefix = d.pop("hostname_prefix", UNSET)

        region = d.pop("region", UNSET)

        server_type = d.pop("server_type", UNSET)

        driver = d.pop("driver", UNSET)

        web_server = d.pop("web_server", UNSET)

        min_free_slots = d.pop("min_free_slots", UNSET)

        product_lines = cast(list[str], d.pop("product_lines", UNSET))

        fleet_scale_out_policy_update = cls(
            enabled=enabled,
            trigger_at_pct=trigger_at_pct,
            max_hosts=max_hosts,
            cooldown_minutes=cooldown_minutes,
            fuse_after=fuse_after,
            capacity=capacity,
            warn_at_pct=warn_at_pct,
            hostname_prefix=hostname_prefix,
            region=region,
            server_type=server_type,
            driver=driver,
            web_server=web_server,
            min_free_slots=min_free_slots,
            product_lines=product_lines,
        )

        fleet_scale_out_policy_update.additional_properties = d
        return fleet_scale_out_policy_update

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
