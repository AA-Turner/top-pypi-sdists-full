from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ci_fleet_health_counts import CiFleetHealthCounts
    from ..models.ci_fleet_health_thresholds import CiFleetHealthThresholds
    from ..models.ci_host_health import CiHostHealth


T = TypeVar("T", bound="CiFleetHealth")


@_attrs_define
class CiFleetHealth:
    """
    Attributes:
        hosts (list[CiHostHealth]):
        roster_ok (bool): `false` means GitHub could not be asked which boxes should exist, so the list is only the
            boxes that reported — a narrower population that by construction excludes any box too broken to report. Treat a
            missing box as unproven.
        counts (CiFleetHealthCounts):
        generated_at (datetime.datetime):
        thresholds (CiFleetHealthThresholds): The engine's own numbers, so the screen cannot disagree with the alerts.
    """

    hosts: list[CiHostHealth]
    roster_ok: bool
    counts: CiFleetHealthCounts
    generated_at: datetime.datetime
    thresholds: CiFleetHealthThresholds
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        hosts = []
        for hosts_item_data in self.hosts:
            hosts_item = hosts_item_data.to_dict()
            hosts.append(hosts_item)

        roster_ok = self.roster_ok

        counts = self.counts.to_dict()

        generated_at = self.generated_at.isoformat()

        thresholds = self.thresholds.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "hosts": hosts,
                "roster_ok": roster_ok,
                "counts": counts,
                "generated_at": generated_at,
                "thresholds": thresholds,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ci_fleet_health_counts import CiFleetHealthCounts  # noqa: PLC0415
        from ..models.ci_fleet_health_thresholds import CiFleetHealthThresholds  # noqa: PLC0415
        from ..models.ci_host_health import CiHostHealth  # noqa: PLC0415

        d = dict(src_dict)
        hosts = []
        _hosts = d.pop("hosts")
        for hosts_item_data in _hosts:
            hosts_item = CiHostHealth.from_dict(hosts_item_data)

            hosts.append(hosts_item)

        roster_ok = d.pop("roster_ok")

        counts = CiFleetHealthCounts.from_dict(d.pop("counts"))

        generated_at = datetime.datetime.fromisoformat(d.pop("generated_at"))

        thresholds = CiFleetHealthThresholds.from_dict(d.pop("thresholds"))

        ci_fleet_health = cls(
            hosts=hosts,
            roster_ok=roster_ok,
            counts=counts,
            generated_at=generated_at,
            thresholds=thresholds,
        )

        ci_fleet_health.additional_properties = d
        return ci_fleet_health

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
