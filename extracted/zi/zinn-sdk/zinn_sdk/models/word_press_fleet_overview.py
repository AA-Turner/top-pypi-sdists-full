from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.word_press_fleet_overview_by_deploy_target import WordPressFleetOverviewByDeployTarget
    from ..models.word_press_fleet_overview_by_product_line import WordPressFleetOverviewByProductLine


T = TypeVar("T", bound="WordPressFleetOverview")


@_attrs_define
class WordPressFleetOverview:
    """The estate's posture, counted over every site in scope.

    Attributes:
        total (int):
        installed (int):
        core_updates (int):
        component_updates (int):
        current (int):
        unknown (int):
        not_installed (int):
        unreachable (int): Sites whose homepage answered 4xx/5xx, or did not answer at all.
        never_collected (int): Sites nobody has ever asked. Reported separately from `unknown`, which also covers *"we
            asked and the platform declined to say"*.
        healthy (int): Sites assessed, with no critical finding.
        unhealthy (int): Sites assessed, with at least one critical finding.
        health_unknown (int): ⛔⛔ **Sites we have not assessed, and the counter that makes the other two honest.**
            `healthy + unhealthy + health_unknown == total`, always. Without it an estate nobody had ever looked at would
            render as *"0 unhealthy"*, which is precisely the screen this feature was built to stop showing.
        by_deploy_target (WordPressFleetOverviewByDeployTarget):
        by_product_line (WordPressFleetOverviewByProductLine):
    """

    total: int
    installed: int
    core_updates: int
    component_updates: int
    current: int
    unknown: int
    not_installed: int
    unreachable: int
    never_collected: int
    healthy: int
    unhealthy: int
    health_unknown: int
    by_deploy_target: WordPressFleetOverviewByDeployTarget
    by_product_line: WordPressFleetOverviewByProductLine

    def to_dict(self) -> dict[str, Any]:
        total = self.total

        installed = self.installed

        core_updates = self.core_updates

        component_updates = self.component_updates

        current = self.current

        unknown = self.unknown

        not_installed = self.not_installed

        unreachable = self.unreachable

        never_collected = self.never_collected

        healthy = self.healthy

        unhealthy = self.unhealthy

        health_unknown = self.health_unknown

        by_deploy_target = self.by_deploy_target.to_dict()

        by_product_line = self.by_product_line.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "total": total,
                "installed": installed,
                "core_updates": core_updates,
                "component_updates": component_updates,
                "current": current,
                "unknown": unknown,
                "not_installed": not_installed,
                "unreachable": unreachable,
                "never_collected": never_collected,
                "healthy": healthy,
                "unhealthy": unhealthy,
                "health_unknown": health_unknown,
                "by_deploy_target": by_deploy_target,
                "by_product_line": by_product_line,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.word_press_fleet_overview_by_deploy_target import WordPressFleetOverviewByDeployTarget  # noqa: PLC0415
        from ..models.word_press_fleet_overview_by_product_line import WordPressFleetOverviewByProductLine  # noqa: PLC0415

        d = dict(src_dict)
        total = d.pop("total")

        installed = d.pop("installed")

        core_updates = d.pop("core_updates")

        component_updates = d.pop("component_updates")

        current = d.pop("current")

        unknown = d.pop("unknown")

        not_installed = d.pop("not_installed")

        unreachable = d.pop("unreachable")

        never_collected = d.pop("never_collected")

        healthy = d.pop("healthy")

        unhealthy = d.pop("unhealthy")

        health_unknown = d.pop("health_unknown")

        by_deploy_target = WordPressFleetOverviewByDeployTarget.from_dict(d.pop("by_deploy_target"))

        by_product_line = WordPressFleetOverviewByProductLine.from_dict(d.pop("by_product_line"))

        word_press_fleet_overview = cls(
            total=total,
            installed=installed,
            core_updates=core_updates,
            component_updates=component_updates,
            current=current,
            unknown=unknown,
            not_installed=not_installed,
            unreachable=unreachable,
            never_collected=never_collected,
            healthy=healthy,
            unhealthy=unhealthy,
            health_unknown=health_unknown,
            by_deploy_target=by_deploy_target,
            by_product_line=by_product_line,
        )

        return word_press_fleet_overview
