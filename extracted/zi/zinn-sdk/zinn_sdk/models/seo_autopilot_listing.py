from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_autopilot_listing_group import SeoAutopilotListingGroup
from ..models.seo_autopilot_listing_state import SeoAutopilotListingState

if TYPE_CHECKING:
    from ..models.seo_autopilot_listing_task import SeoAutopilotListingTask
    from ..models.seo_autopilot_team_task import SeoAutopilotTeamTask
    from ..models.seo_how_to_shot import SeoHowToShot


T = TypeVar("T", bound="SeoAutopilotListing")


@_attrs_define
class SeoAutopilotListing:
    """
    Attributes:
        how_to (list[SeoHowToShot]): The directory's how-to pictures in walk order: taken by the weekly recipe-health
            dry run on our own brand, every form field blurred, replaced when the recipe changes. Sent only while the
            customer has a step to take here; empty when the directory has no recipe or no pictures yet. Load each from `GET
            /v1/seo-autopilot/how-to-shots/{id}`.
        group (SeoAutopilotListingGroup): The Listings page group: needs_you = a step only the customer can take is
            open; done = live or already there; not_for_you = skipped or refused (skip_reason says why); on_it = everything
            we are still working on.
        id (UUID):
        brand_id (UUID):
        source_domain (str):
        source_name (str):
        state (SeoAutopilotListingState): verified = the directory's verify mail was clicked (the account is confirmed)
            but the public page has not been read yet; it is re-read daily and is never counted live until it is.
        skip_reason (str):
        listing_url (str):
        nap_score (int | None):
        last_checked_at (datetime.datetime | None):
        tasks (list[SeoAutopilotListingTask]):
        team_task (None | SeoAutopilotTeamTask): The oldest open step OUR team is taking on this listing (a captcha, a
            manual submission). The customer has nothing to do; null when no staff step is open.
    """

    how_to: list[SeoHowToShot]
    group: SeoAutopilotListingGroup
    id: UUID
    brand_id: UUID
    source_domain: str
    source_name: str
    state: SeoAutopilotListingState
    skip_reason: str
    listing_url: str
    nap_score: int | None
    last_checked_at: datetime.datetime | None
    tasks: list[SeoAutopilotListingTask]
    team_task: None | SeoAutopilotTeamTask
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.seo_autopilot_team_task import SeoAutopilotTeamTask  # noqa: PLC0415

        how_to = []
        for how_to_item_data in self.how_to:
            how_to_item = how_to_item_data.to_dict()
            how_to.append(how_to_item)

        group = self.group.value

        id = str(self.id)

        brand_id = str(self.brand_id)

        source_domain = self.source_domain

        source_name = self.source_name

        state = self.state.value

        skip_reason = self.skip_reason

        listing_url = self.listing_url

        nap_score: int | None
        nap_score = self.nap_score

        last_checked_at: None | str
        if isinstance(self.last_checked_at, datetime.datetime):
            last_checked_at = self.last_checked_at.isoformat()
        else:
            last_checked_at = self.last_checked_at

        tasks = []
        for tasks_item_data in self.tasks:
            tasks_item = tasks_item_data.to_dict()
            tasks.append(tasks_item)

        team_task: dict[str, Any] | None
        if isinstance(self.team_task, SeoAutopilotTeamTask):
            team_task = self.team_task.to_dict()
        else:
            team_task = self.team_task

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "how_to": how_to,
                "group": group,
                "id": id,
                "brand_id": brand_id,
                "source_domain": source_domain,
                "source_name": source_name,
                "state": state,
                "skip_reason": skip_reason,
                "listing_url": listing_url,
                "nap_score": nap_score,
                "last_checked_at": last_checked_at,
                "tasks": tasks,
                "team_task": team_task,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_autopilot_listing_task import SeoAutopilotListingTask  # noqa: PLC0415
        from ..models.seo_autopilot_team_task import SeoAutopilotTeamTask  # noqa: PLC0415
        from ..models.seo_how_to_shot import SeoHowToShot  # noqa: PLC0415

        d = dict(src_dict)
        how_to = []
        _how_to = d.pop("how_to")
        for how_to_item_data in _how_to:
            how_to_item = SeoHowToShot.from_dict(how_to_item_data)

            how_to.append(how_to_item)

        group = SeoAutopilotListingGroup(d.pop("group"))

        id = UUID(d.pop("id"))

        brand_id = UUID(d.pop("brand_id"))

        source_domain = d.pop("source_domain")

        source_name = d.pop("source_name")

        state = SeoAutopilotListingState(d.pop("state"))

        skip_reason = d.pop("skip_reason")

        listing_url = d.pop("listing_url")

        def _parse_nap_score(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        nap_score = _parse_nap_score(d.pop("nap_score"))

        def _parse_last_checked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_checked_at = _parse_last_checked_at(d.pop("last_checked_at"))

        tasks = []
        _tasks = d.pop("tasks")
        for tasks_item_data in _tasks:
            tasks_item = SeoAutopilotListingTask.from_dict(tasks_item_data)

            tasks.append(tasks_item)

        def _parse_team_task(data: object) -> None | SeoAutopilotTeamTask:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                team_task_type_1 = SeoAutopilotTeamTask.from_dict(data)

                return team_task_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SeoAutopilotTeamTask, data)

        team_task = _parse_team_task(d.pop("team_task"))

        seo_autopilot_listing = cls(
            how_to=how_to,
            group=group,
            id=id,
            brand_id=brand_id,
            source_domain=source_domain,
            source_name=source_name,
            state=state,
            skip_reason=skip_reason,
            listing_url=listing_url,
            nap_score=nap_score,
            last_checked_at=last_checked_at,
            tasks=tasks,
            team_task=team_task,
        )

        seo_autopilot_listing.additional_properties = d
        return seo_autopilot_listing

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
