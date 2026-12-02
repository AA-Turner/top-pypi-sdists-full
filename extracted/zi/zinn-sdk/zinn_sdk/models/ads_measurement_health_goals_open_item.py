from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.ads_measurement_health_goals_open_item_why import AdsMeasurementHealthGoalsOpenItemWhy

T = TypeVar("T", bound="AdsMeasurementHealthGoalsOpenItem")


@_attrs_define
class AdsMeasurementHealthGoalsOpenItem:
    """
    Attributes:
        id (UUID):
        why (AdsMeasurementHealthGoalsOpenItemWhy):
        campaign (str):
        campaign_id (str):
        goal (str):
        goals (list[str]):
        since (datetime.datetime):
    """

    id: UUID
    why: AdsMeasurementHealthGoalsOpenItemWhy
    campaign: str
    campaign_id: str
    goal: str
    goals: list[str]
    since: datetime.datetime

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        why = self.why.value

        campaign = self.campaign

        campaign_id = self.campaign_id

        goal = self.goal

        goals = self.goals

        since = self.since.isoformat()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "why": why,
                "campaign": campaign,
                "campaign_id": campaign_id,
                "goal": goal,
                "goals": goals,
                "since": since,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        why = AdsMeasurementHealthGoalsOpenItemWhy(d.pop("why"))

        campaign = d.pop("campaign")

        campaign_id = d.pop("campaign_id")

        goal = d.pop("goal")

        goals = cast(list[str], d.pop("goals"))

        since = datetime.datetime.fromisoformat(d.pop("since"))

        ads_measurement_health_goals_open_item = cls(
            id=id,
            why=why,
            campaign=campaign,
            campaign_id=campaign_id,
            goal=goal,
            goals=goals,
            since=since,
        )

        return ads_measurement_health_goals_open_item
