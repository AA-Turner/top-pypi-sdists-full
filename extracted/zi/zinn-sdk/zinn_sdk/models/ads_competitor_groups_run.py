from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_competitor_group import AdsCompetitorGroup


T = TypeVar("T", bound="AdsCompetitorGroupsRun")


@_attrs_define
class AdsCompetitorGroupsRun:
    """
    Attributes:
        at (datetime.datetime):
        skipped (str): Empty when it ran; else why not (competitorsOff, notInGoodStanding, ...).
        proposed (int):
        waiting (int):
        covered (int): Rival + language pairs that already have a group or a decided proposal.
        groups (list[AdsCompetitorGroup]):
        applied (int | Unset): za-71: builds and blocks the Automatic mode sent.
        blocked (int | Unset): za-71: blocks decided this run (applied or proposed).
        found_rivals (int | Unset): za-73: found competitors waiting for a person to add or dismiss.
    """

    at: datetime.datetime
    skipped: str
    proposed: int
    waiting: int
    covered: int
    groups: list[AdsCompetitorGroup]
    applied: int | Unset = UNSET
    blocked: int | Unset = UNSET
    found_rivals: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        at = self.at.isoformat()

        skipped = self.skipped

        proposed = self.proposed

        waiting = self.waiting

        covered = self.covered

        groups = []
        for groups_item_data in self.groups:
            groups_item = groups_item_data.to_dict()
            groups.append(groups_item)

        applied = self.applied

        blocked = self.blocked

        found_rivals = self.found_rivals

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "at": at,
                "skipped": skipped,
                "proposed": proposed,
                "waiting": waiting,
                "covered": covered,
                "groups": groups,
            }
        )
        if applied is not UNSET:
            field_dict["applied"] = applied
        if blocked is not UNSET:
            field_dict["blocked"] = blocked
        if found_rivals is not UNSET:
            field_dict["found_rivals"] = found_rivals

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_competitor_group import AdsCompetitorGroup  # noqa: PLC0415

        d = dict(src_dict)
        at = datetime.datetime.fromisoformat(d.pop("at"))

        skipped = d.pop("skipped")

        proposed = d.pop("proposed")

        waiting = d.pop("waiting")

        covered = d.pop("covered")

        groups = []
        _groups = d.pop("groups")
        for groups_item_data in _groups:
            groups_item = AdsCompetitorGroup.from_dict(groups_item_data)

            groups.append(groups_item)

        applied = d.pop("applied", UNSET)

        blocked = d.pop("blocked", UNSET)

        found_rivals = d.pop("found_rivals", UNSET)

        ads_competitor_groups_run = cls(
            at=at,
            skipped=skipped,
            proposed=proposed,
            waiting=waiting,
            covered=covered,
            groups=groups,
            applied=applied,
            blocked=blocked,
            found_rivals=found_rivals,
        )

        ads_competitor_groups_run.additional_properties = d
        return ads_competitor_groups_run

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
