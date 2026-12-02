from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.index_monitoring_allowance import IndexMonitoringAllowance
    from ..models.index_monitoring_target import IndexMonitoringTarget


T = TypeVar("T", bound="IndexMonitoring")


@_attrs_define
class IndexMonitoring:
    """
    Attributes:
        daily (bool): Checks run daily rather than weekly.
        daily_from_plan (bool): The daily cadence came from the plan rather than a standalone add-on. ⭐ An upsell
            surface reads this to say "included in your plan" instead of offering to sell something the customer already
            has.
        sections (IndexMonitoringAllowance): One counted allowance, always with its denominator. ⛔ `remaining` alone is
            not renderable: it reads the same on an allowance of 3 with nothing used as on an allowance of 100 with 97 used,
            and only one of those is worth offering an upgrade for.
        external_sites (IndexMonitoringAllowance): One counted allowance, always with its denominator. ⛔ `remaining`
            alone is not renderable: it reads the same on an allowance of 3 with nothing used as on an allowance of 100 with
            97 used, and only one of those is worth offering an upgrade for.
        targets (list[IndexMonitoringTarget]):
    """

    daily: bool
    daily_from_plan: bool
    sections: IndexMonitoringAllowance
    external_sites: IndexMonitoringAllowance
    targets: list[IndexMonitoringTarget]

    def to_dict(self) -> dict[str, Any]:
        daily = self.daily

        daily_from_plan = self.daily_from_plan

        sections = self.sections.to_dict()

        external_sites = self.external_sites.to_dict()

        targets = []
        for targets_item_data in self.targets:
            targets_item = targets_item_data.to_dict()
            targets.append(targets_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "daily": daily,
                "daily_from_plan": daily_from_plan,
                "sections": sections,
                "external_sites": external_sites,
                "targets": targets,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.index_monitoring_allowance import IndexMonitoringAllowance  # noqa: PLC0415
        from ..models.index_monitoring_target import IndexMonitoringTarget  # noqa: PLC0415

        d = dict(src_dict)
        daily = d.pop("daily")

        daily_from_plan = d.pop("daily_from_plan")

        sections = IndexMonitoringAllowance.from_dict(d.pop("sections"))

        external_sites = IndexMonitoringAllowance.from_dict(d.pop("external_sites"))

        targets = []
        _targets = d.pop("targets")
        for targets_item_data in _targets:
            targets_item = IndexMonitoringTarget.from_dict(targets_item_data)

            targets.append(targets_item)

        index_monitoring = cls(
            daily=daily,
            daily_from_plan=daily_from_plan,
            sections=sections,
            external_sites=external_sites,
            targets=targets,
        )

        return index_monitoring
