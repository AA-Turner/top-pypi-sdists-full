from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="AdsMeasurementHealthGoalsSwitchedOffItem")


@_attrs_define
class AdsMeasurementHealthGoalsSwitchedOffItem:
    """
    Attributes:
        id (UUID):
        campaign (str):
        goal (str):
        at (datetime.datetime | None):
    """

    id: UUID
    campaign: str
    goal: str
    at: datetime.datetime | None

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        campaign = self.campaign

        goal = self.goal

        at: None | str
        if isinstance(self.at, datetime.datetime):
            at = self.at.isoformat()
        else:
            at = self.at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "campaign": campaign,
                "goal": goal,
                "at": at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        campaign = d.pop("campaign")

        goal = d.pop("goal")

        def _parse_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                at_type_0 = datetime.datetime.fromisoformat(data)

                return at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        at = _parse_at(d.pop("at"))

        ads_measurement_health_goals_switched_off_item = cls(
            id=id,
            campaign=campaign,
            goal=goal,
            at=at,
        )

        return ads_measurement_health_goals_switched_off_item
