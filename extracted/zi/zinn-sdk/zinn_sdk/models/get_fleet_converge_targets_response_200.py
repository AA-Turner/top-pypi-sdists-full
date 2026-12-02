from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.get_fleet_converge_targets_response_200_not_yet_item import (
        GetFleetConvergeTargetsResponse200NotYetItem,
    )
    from ..models.get_fleet_converge_targets_response_200_targets_item import (
        GetFleetConvergeTargetsResponse200TargetsItem,
    )
    from ..models.get_fleet_converge_targets_response_200_uncovered_item import (
        GetFleetConvergeTargetsResponse200UncoveredItem,
    )


T = TypeVar("T", bound="GetFleetConvergeTargetsResponse200")


@_attrs_define
class GetFleetConvergeTargetsResponse200:
    """
    Attributes:
        targets (list[GetFleetConvergeTargetsResponse200TargetsItem]):
        uncovered (list[GetFleetConvergeTargetsResponse200UncoveredItem]): Boxes the automation cannot reach, each with
            a stated reason. A non-empty list fails the converge run.
        not_yet (list[GetFleetConvergeTargetsResponse200NotYetItem]): Boxes not yet expected to be reachable —
            `provisioning` (declared but not yet wired; `set_worker_origin` is a separate step by design) and
            `decommissioned`. These do NOT fail the run: an enforcement that reddens every time somebody adds a machine is
            muted within a week. They are reported rather than dropped, because a box stuck in `provisioning` for a week is
            a real fault. ⛔ `down` is deliberately absent — a box that has missed its heartbeats is exactly the one worth
            converging. `retired`: a customer's own server (`zinn-worker-own-*`) whose machine is cancelled or gone — never
            converged (a queued converge rebuilt a retired box's estate, D52323); the converge job re-asks this immediately
            before it acts.
        total (int):
        summary (str): Every count in one line. `covered N` alone is the reassuring half and is never reported without
            the others beside it.
    """

    targets: list[GetFleetConvergeTargetsResponse200TargetsItem]
    uncovered: list[GetFleetConvergeTargetsResponse200UncoveredItem]
    not_yet: list[GetFleetConvergeTargetsResponse200NotYetItem]
    total: int
    summary: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        targets = []
        for targets_item_data in self.targets:
            targets_item = targets_item_data.to_dict()
            targets.append(targets_item)

        uncovered = []
        for uncovered_item_data in self.uncovered:
            uncovered_item = uncovered_item_data.to_dict()
            uncovered.append(uncovered_item)

        not_yet = []
        for not_yet_item_data in self.not_yet:
            not_yet_item = not_yet_item_data.to_dict()
            not_yet.append(not_yet_item)

        total = self.total

        summary = self.summary

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "targets": targets,
                "uncovered": uncovered,
                "not_yet": not_yet,
                "total": total,
                "summary": summary,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.get_fleet_converge_targets_response_200_not_yet_item import (
            GetFleetConvergeTargetsResponse200NotYetItem,  # noqa: PLC0415
        )
        from ..models.get_fleet_converge_targets_response_200_targets_item import (
            GetFleetConvergeTargetsResponse200TargetsItem,  # noqa: PLC0415
        )
        from ..models.get_fleet_converge_targets_response_200_uncovered_item import (
            GetFleetConvergeTargetsResponse200UncoveredItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        targets = []
        _targets = d.pop("targets")
        for targets_item_data in _targets:
            targets_item = GetFleetConvergeTargetsResponse200TargetsItem.from_dict(targets_item_data)

            targets.append(targets_item)

        uncovered = []
        _uncovered = d.pop("uncovered")
        for uncovered_item_data in _uncovered:
            uncovered_item = GetFleetConvergeTargetsResponse200UncoveredItem.from_dict(uncovered_item_data)

            uncovered.append(uncovered_item)

        not_yet = []
        _not_yet = d.pop("not_yet")
        for not_yet_item_data in _not_yet:
            not_yet_item = GetFleetConvergeTargetsResponse200NotYetItem.from_dict(not_yet_item_data)

            not_yet.append(not_yet_item)

        total = d.pop("total")

        summary = d.pop("summary")

        get_fleet_converge_targets_response_200 = cls(
            targets=targets,
            uncovered=uncovered,
            not_yet=not_yet,
            total=total,
            summary=summary,
        )

        get_fleet_converge_targets_response_200.additional_properties = d
        return get_fleet_converge_targets_response_200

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
