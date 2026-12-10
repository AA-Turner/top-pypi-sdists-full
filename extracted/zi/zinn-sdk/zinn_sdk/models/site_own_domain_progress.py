from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_own_domain_progress_step import SiteOwnDomainProgressStep
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_own_domain_progress_steps_item import SiteOwnDomainProgressStepsItem
    from ..models.site_own_domain_progress_timeline_item import SiteOwnDomainProgressTimelineItem


T = TypeVar("T", bound="SiteOwnDomainProgress")


@_attrs_define
class SiteOwnDomainProgress:
    """Where the site is on the "Attach your own domain" ladder (SITEDOMAIN 1108#21): `waiting` (DNS does not reach us yet)
    -> `found` (it does; confirming) -> `ssl` (reached; certificate being issued) -> `live`. `no_domain` = the site is
    on its free preview address only. `checked_at` is the last DNS reading, `next_check_at` when the fast ladder looks
    next (every 30 s for 10 min, every 2 min to an hour, then backing off; null when it is not watching).

        Attributes:
            step (SiteOwnDomainProgressStep):
            steps (list[SiteOwnDomainProgressStepsItem]):
            checked_at (datetime.datetime | None):
            next_check_at (datetime.datetime | None):
            watching (bool):
            live_since (datetime.datetime | None):
            timeline (list[SiteOwnDomainProgressTimelineItem] | Unset): P4-030: the customer-facing add-a-domain timeline,
                in order: name accepted, how it will be pointed, the DNS records, checking your DNS, the HTTPS certificate, the
                site answering over HTTPS, and the mail records step only when the domain has a mail service. Empty while the
                site is on its free address. Derived from the step; the ladder is unchanged.
            gave_up_at (datetime.datetime | None | Unset):
    """

    step: SiteOwnDomainProgressStep
    steps: list[SiteOwnDomainProgressStepsItem]
    checked_at: datetime.datetime | None
    next_check_at: datetime.datetime | None
    watching: bool
    live_since: datetime.datetime | None
    timeline: list[SiteOwnDomainProgressTimelineItem] | Unset = UNSET
    gave_up_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        step = self.step.value

        steps = []
        for steps_item_data in self.steps:
            steps_item = steps_item_data.to_dict()
            steps.append(steps_item)

        checked_at: None | str
        if isinstance(self.checked_at, datetime.datetime):
            checked_at = self.checked_at.isoformat()
        else:
            checked_at = self.checked_at

        next_check_at: None | str
        if isinstance(self.next_check_at, datetime.datetime):
            next_check_at = self.next_check_at.isoformat()
        else:
            next_check_at = self.next_check_at

        watching = self.watching

        live_since: None | str
        if isinstance(self.live_since, datetime.datetime):
            live_since = self.live_since.isoformat()
        else:
            live_since = self.live_since

        timeline: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.timeline, Unset):
            timeline = []
            for timeline_item_data in self.timeline:
                timeline_item = timeline_item_data.to_dict()
                timeline.append(timeline_item)

        gave_up_at: None | str | Unset
        if isinstance(self.gave_up_at, Unset):
            gave_up_at = UNSET
        elif isinstance(self.gave_up_at, datetime.datetime):
            gave_up_at = self.gave_up_at.isoformat()
        else:
            gave_up_at = self.gave_up_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "step": step,
                "steps": steps,
                "checked_at": checked_at,
                "next_check_at": next_check_at,
                "watching": watching,
                "live_since": live_since,
            }
        )
        if timeline is not UNSET:
            field_dict["timeline"] = timeline
        if gave_up_at is not UNSET:
            field_dict["gave_up_at"] = gave_up_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_own_domain_progress_steps_item import SiteOwnDomainProgressStepsItem  # noqa: PLC0415
        from ..models.site_own_domain_progress_timeline_item import SiteOwnDomainProgressTimelineItem  # noqa: PLC0415

        d = dict(src_dict)
        step = SiteOwnDomainProgressStep(d.pop("step"))

        steps = []
        _steps = d.pop("steps")
        for steps_item_data in _steps:
            steps_item = SiteOwnDomainProgressStepsItem.from_dict(steps_item_data)

            steps.append(steps_item)

        def _parse_checked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        checked_at = _parse_checked_at(d.pop("checked_at"))

        def _parse_next_check_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                next_check_at_type_0 = datetime.datetime.fromisoformat(data)

                return next_check_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        next_check_at = _parse_next_check_at(d.pop("next_check_at"))

        watching = d.pop("watching")

        def _parse_live_since(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                live_since_type_0 = datetime.datetime.fromisoformat(data)

                return live_since_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        live_since = _parse_live_since(d.pop("live_since"))

        _timeline = d.pop("timeline", UNSET)
        timeline: list[SiteOwnDomainProgressTimelineItem] | Unset = UNSET
        if _timeline is not UNSET:
            timeline = []
            for timeline_item_data in _timeline:
                timeline_item = SiteOwnDomainProgressTimelineItem.from_dict(timeline_item_data)

                timeline.append(timeline_item)

        def _parse_gave_up_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                gave_up_at_type_0 = datetime.datetime.fromisoformat(data)

                return gave_up_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        gave_up_at = _parse_gave_up_at(d.pop("gave_up_at", UNSET))

        site_own_domain_progress = cls(
            step=step,
            steps=steps,
            checked_at=checked_at,
            next_check_at=next_check_at,
            watching=watching,
            live_since=live_since,
            timeline=timeline,
            gave_up_at=gave_up_at,
        )

        site_own_domain_progress.additional_properties = d
        return site_own_domain_progress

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
