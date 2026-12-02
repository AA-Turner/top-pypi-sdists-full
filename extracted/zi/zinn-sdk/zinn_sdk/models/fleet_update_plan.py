from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.fleet_host_plan import FleetHostPlan


T = TypeVar("T", bound="FleetUpdatePlan")


@_attrs_define
class FleetUpdatePlan:
    """What the update agent will do next. The `reason` is never empty: a scheduled job that silently does nothing is
    indistinguishable from one that is broken.

        Attributes:
            window (str): The maintenance window as a human string, e.g. `01:00-05:00 UTC`, or `always (no maintenance
                window is configured)`. A string rather than two numbers, so the client is not a second place the window is
                described.
            window_open (bool):
            window_opens_at (datetime.datetime | None): Null when no window is configured. Otherwise the next moment it
                opens.
            next_hostname (str): Empty when the wave will touch nothing on the next tick; `reason` says why.
            reason (str):
            blocked (bool): Stopped and needs a human — NOT merely "not doing anything". A wave soaking, or waiting for its
                window, is working.
            hosts (list[FleetHostPlan]):
    """

    window: str
    window_open: bool
    window_opens_at: datetime.datetime | None
    next_hostname: str
    reason: str
    blocked: bool
    hosts: list[FleetHostPlan]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        window = self.window

        window_open = self.window_open

        window_opens_at: None | str
        if isinstance(self.window_opens_at, datetime.datetime):
            window_opens_at = self.window_opens_at.isoformat()
        else:
            window_opens_at = self.window_opens_at

        next_hostname = self.next_hostname

        reason = self.reason

        blocked = self.blocked

        hosts = []
        for hosts_item_data in self.hosts:
            hosts_item = hosts_item_data.to_dict()
            hosts.append(hosts_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "window": window,
                "window_open": window_open,
                "window_opens_at": window_opens_at,
                "next_hostname": next_hostname,
                "reason": reason,
                "blocked": blocked,
                "hosts": hosts,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.fleet_host_plan import FleetHostPlan  # noqa: PLC0415

        d = dict(src_dict)
        window = d.pop("window")

        window_open = d.pop("window_open")

        def _parse_window_opens_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                window_opens_at_type_0 = datetime.datetime.fromisoformat(data)

                return window_opens_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        window_opens_at = _parse_window_opens_at(d.pop("window_opens_at"))

        next_hostname = d.pop("next_hostname")

        reason = d.pop("reason")

        blocked = d.pop("blocked")

        hosts = []
        _hosts = d.pop("hosts")
        for hosts_item_data in _hosts:
            hosts_item = FleetHostPlan.from_dict(hosts_item_data)

            hosts.append(hosts_item)

        fleet_update_plan = cls(
            window=window,
            window_open=window_open,
            window_opens_at=window_opens_at,
            next_hostname=next_hostname,
            reason=reason,
            blocked=blocked,
            hosts=hosts,
        )

        fleet_update_plan.additional_properties = d
        return fleet_update_plan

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
