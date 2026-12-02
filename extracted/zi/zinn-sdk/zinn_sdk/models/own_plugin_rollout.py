from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.own_plugin_rollout_status import OwnPluginRolloutStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.own_plugin_rollout_common import OwnPluginRolloutCommon
    from ..models.own_plugin_rollout_stratum import OwnPluginRolloutStratum


T = TypeVar("T", bound="OwnPluginRollout")


@_attrs_define
class OwnPluginRollout:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        slug (str):
        version (str):
        status (OwnPluginRolloutStatus):
        first_seen_at (datetime.datetime): When the 24-hour clock started.
        deadline_at (datetime.datetime):
        carrying (int): Sites whose last inventory has the plugin.
        on_version (int):
        remaining (int): Sites in good standing still to be updated, including sites never inventoried.
        canary_passed (int):
        sampled_passed (int): Customer sites that passed the full browser check.
        sampled_rolled_back (int):
        quick_passed (int):
        quick_rolled_back (int):
        rolled_back (int):
        in_flight (int):
        strata_total (int):
        strata_covered (int): Site types with their two full passes.
        strata (list[OwnPluginRolloutStratum]):
        on_track (bool):
        projected_finish_at (datetime.datetime | None):
        rate_per_hour (float):
        overrun_seconds (float): How far past the deadline the projection is (0 = on time).
        common (OwnPluginRolloutCommon | Unset): The themes and plugins common enough (>= 0.5%) to be their own type.
    """

    id: UUID
    slug: str
    version: str
    status: OwnPluginRolloutStatus
    first_seen_at: datetime.datetime
    deadline_at: datetime.datetime
    carrying: int
    on_version: int
    remaining: int
    canary_passed: int
    sampled_passed: int
    sampled_rolled_back: int
    quick_passed: int
    quick_rolled_back: int
    rolled_back: int
    in_flight: int
    strata_total: int
    strata_covered: int
    strata: list[OwnPluginRolloutStratum]
    on_track: bool
    projected_finish_at: datetime.datetime | None
    rate_per_hour: float
    overrun_seconds: float
    common: OwnPluginRolloutCommon | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        slug = self.slug

        version = self.version

        status = self.status.value

        first_seen_at = self.first_seen_at.isoformat()

        deadline_at = self.deadline_at.isoformat()

        carrying = self.carrying

        on_version = self.on_version

        remaining = self.remaining

        canary_passed = self.canary_passed

        sampled_passed = self.sampled_passed

        sampled_rolled_back = self.sampled_rolled_back

        quick_passed = self.quick_passed

        quick_rolled_back = self.quick_rolled_back

        rolled_back = self.rolled_back

        in_flight = self.in_flight

        strata_total = self.strata_total

        strata_covered = self.strata_covered

        strata = []
        for strata_item_data in self.strata:
            strata_item = strata_item_data.to_dict()
            strata.append(strata_item)

        on_track = self.on_track

        projected_finish_at: None | str
        if isinstance(self.projected_finish_at, datetime.datetime):
            projected_finish_at = self.projected_finish_at.isoformat()
        else:
            projected_finish_at = self.projected_finish_at

        rate_per_hour = self.rate_per_hour

        overrun_seconds = self.overrun_seconds

        common: dict[str, Any] | Unset = UNSET
        if not isinstance(self.common, Unset):
            common = self.common.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "slug": slug,
                "version": version,
                "status": status,
                "first_seen_at": first_seen_at,
                "deadline_at": deadline_at,
                "carrying": carrying,
                "on_version": on_version,
                "remaining": remaining,
                "canary_passed": canary_passed,
                "sampled_passed": sampled_passed,
                "sampled_rolled_back": sampled_rolled_back,
                "quick_passed": quick_passed,
                "quick_rolled_back": quick_rolled_back,
                "rolled_back": rolled_back,
                "in_flight": in_flight,
                "strata_total": strata_total,
                "strata_covered": strata_covered,
                "strata": strata,
                "on_track": on_track,
                "projected_finish_at": projected_finish_at,
                "rate_per_hour": rate_per_hour,
                "overrun_seconds": overrun_seconds,
            }
        )
        if common is not UNSET:
            field_dict["common"] = common

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.own_plugin_rollout_common import OwnPluginRolloutCommon  # noqa: PLC0415
        from ..models.own_plugin_rollout_stratum import OwnPluginRolloutStratum  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        slug = d.pop("slug")

        version = d.pop("version")

        status = OwnPluginRolloutStatus(d.pop("status"))

        first_seen_at = datetime.datetime.fromisoformat(d.pop("first_seen_at"))

        deadline_at = datetime.datetime.fromisoformat(d.pop("deadline_at"))

        carrying = d.pop("carrying")

        on_version = d.pop("on_version")

        remaining = d.pop("remaining")

        canary_passed = d.pop("canary_passed")

        sampled_passed = d.pop("sampled_passed")

        sampled_rolled_back = d.pop("sampled_rolled_back")

        quick_passed = d.pop("quick_passed")

        quick_rolled_back = d.pop("quick_rolled_back")

        rolled_back = d.pop("rolled_back")

        in_flight = d.pop("in_flight")

        strata_total = d.pop("strata_total")

        strata_covered = d.pop("strata_covered")

        strata = []
        _strata = d.pop("strata")
        for strata_item_data in _strata:
            strata_item = OwnPluginRolloutStratum.from_dict(strata_item_data)

            strata.append(strata_item)

        on_track = d.pop("on_track")

        def _parse_projected_finish_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                projected_finish_at_type_0 = datetime.datetime.fromisoformat(data)

                return projected_finish_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        projected_finish_at = _parse_projected_finish_at(d.pop("projected_finish_at"))

        rate_per_hour = d.pop("rate_per_hour")

        overrun_seconds = d.pop("overrun_seconds")

        _common = d.pop("common", UNSET)
        common: OwnPluginRolloutCommon | Unset
        if isinstance(_common, Unset):
            common = UNSET
        else:
            common = OwnPluginRolloutCommon.from_dict(_common)

        own_plugin_rollout = cls(
            id=id,
            slug=slug,
            version=version,
            status=status,
            first_seen_at=first_seen_at,
            deadline_at=deadline_at,
            carrying=carrying,
            on_version=on_version,
            remaining=remaining,
            canary_passed=canary_passed,
            sampled_passed=sampled_passed,
            sampled_rolled_back=sampled_rolled_back,
            quick_passed=quick_passed,
            quick_rolled_back=quick_rolled_back,
            rolled_back=rolled_back,
            in_flight=in_flight,
            strata_total=strata_total,
            strata_covered=strata_covered,
            strata=strata,
            on_track=on_track,
            projected_finish_at=projected_finish_at,
            rate_per_hour=rate_per_hour,
            overrun_seconds=overrun_seconds,
            common=common,
        )

        own_plugin_rollout.additional_properties = d
        return own_plugin_rollout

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
