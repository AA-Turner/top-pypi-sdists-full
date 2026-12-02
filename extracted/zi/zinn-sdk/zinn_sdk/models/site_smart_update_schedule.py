from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.site_smart_update_schedule_last_outcome_type_1 import SiteSmartUpdateScheduleLastOutcomeType1
from ..models.site_smart_update_schedule_last_outcome_type_2_type_1 import SiteSmartUpdateScheduleLastOutcomeType2Type1
from ..models.site_smart_update_schedule_last_outcome_type_3_type_1 import SiteSmartUpdateScheduleLastOutcomeType3Type1

T = TypeVar("T", bound="SiteSmartUpdateSchedule")


@_attrs_define
class SiteSmartUpdateSchedule:
    """A site's scheduled smart update (docs/1135 §8.1).

    Attributes:
        enabled (bool):
        window_weekday (int | None):
        window_hour (int):
        timezone (str):
        next_due_at (datetime.datetime | None): When the next window starts (UTC); null when off.
        last_attempted_at (datetime.datetime | None):
        last_outcome (None | SiteSmartUpdateScheduleLastOutcomeType1 | SiteSmartUpdateScheduleLastOutcomeType2Type1 |
            SiteSmartUpdateScheduleLastOutcomeType3Type1): What the last window did, as a code the client words: `started`
            (a run was queued, `last_run_id`), `current` (nothing to update), `staging_exists`, `in_flight`,
            `not_in_good_standing` (skipped, resumes when the account is settled), `could_not_start`; null = no window has
            come yet.
        last_run_id (None | UUID):
        saved (bool): Whether this schedule was ever saved. A schedule never saved reads `UTC`, `enabled=false`; clients
            may offer the reader's own zone for it, but a saved zone is always shown as saved.
    """

    enabled: bool
    window_weekday: int | None
    window_hour: int
    timezone: str
    next_due_at: datetime.datetime | None
    last_attempted_at: datetime.datetime | None
    last_outcome: (
        None
        | SiteSmartUpdateScheduleLastOutcomeType1
        | SiteSmartUpdateScheduleLastOutcomeType2Type1
        | SiteSmartUpdateScheduleLastOutcomeType3Type1
    )
    last_run_id: None | UUID
    saved: bool

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        window_weekday: int | None
        window_weekday = self.window_weekday

        window_hour = self.window_hour

        timezone = self.timezone

        next_due_at: None | str
        if isinstance(self.next_due_at, datetime.datetime):
            next_due_at = self.next_due_at.isoformat()
        else:
            next_due_at = self.next_due_at

        last_attempted_at: None | str
        if isinstance(self.last_attempted_at, datetime.datetime):
            last_attempted_at = self.last_attempted_at.isoformat()
        else:
            last_attempted_at = self.last_attempted_at

        last_outcome: None | str
        if isinstance(self.last_outcome, SiteSmartUpdateScheduleLastOutcomeType1):
            last_outcome = self.last_outcome.value
        elif isinstance(self.last_outcome, SiteSmartUpdateScheduleLastOutcomeType2Type1):
            last_outcome = self.last_outcome.value
        elif isinstance(self.last_outcome, SiteSmartUpdateScheduleLastOutcomeType3Type1):
            last_outcome = self.last_outcome.value
        else:
            last_outcome = self.last_outcome

        last_run_id: None | str
        if isinstance(self.last_run_id, UUID):
            last_run_id = str(self.last_run_id)
        else:
            last_run_id = self.last_run_id

        saved = self.saved

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "enabled": enabled,
                "window_weekday": window_weekday,
                "window_hour": window_hour,
                "timezone": timezone,
                "next_due_at": next_due_at,
                "last_attempted_at": last_attempted_at,
                "last_outcome": last_outcome,
                "last_run_id": last_run_id,
                "saved": saved,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled")

        def _parse_window_weekday(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        window_weekday = _parse_window_weekday(d.pop("window_weekday"))

        window_hour = d.pop("window_hour")

        timezone = d.pop("timezone")

        def _parse_next_due_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                next_due_at_type_0 = datetime.datetime.fromisoformat(data)

                return next_due_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        next_due_at = _parse_next_due_at(d.pop("next_due_at"))

        def _parse_last_attempted_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_attempted_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_attempted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_attempted_at = _parse_last_attempted_at(d.pop("last_attempted_at"))

        def _parse_last_outcome(
            data: object,
        ) -> (
            None
            | SiteSmartUpdateScheduleLastOutcomeType1
            | SiteSmartUpdateScheduleLastOutcomeType2Type1
            | SiteSmartUpdateScheduleLastOutcomeType3Type1
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_outcome_type_1 = SiteSmartUpdateScheduleLastOutcomeType1(data)

                return last_outcome_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_outcome_type_2_type_1 = SiteSmartUpdateScheduleLastOutcomeType2Type1(data)

                return last_outcome_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_outcome_type_3_type_1 = SiteSmartUpdateScheduleLastOutcomeType3Type1(data)

                return last_outcome_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                None
                | SiteSmartUpdateScheduleLastOutcomeType1
                | SiteSmartUpdateScheduleLastOutcomeType2Type1
                | SiteSmartUpdateScheduleLastOutcomeType3Type1,
                data,
            )

        last_outcome = _parse_last_outcome(d.pop("last_outcome"))

        def _parse_last_run_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_run_id_type_0 = UUID(data)

                return last_run_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        last_run_id = _parse_last_run_id(d.pop("last_run_id"))

        saved = d.pop("saved")

        site_smart_update_schedule = cls(
            enabled=enabled,
            window_weekday=window_weekday,
            window_hour=window_hour,
            timezone=timezone,
            next_due_at=next_due_at,
            last_attempted_at=last_attempted_at,
            last_outcome=last_outcome,
            last_run_id=last_run_id,
            saved=saved,
        )

        return site_smart_update_schedule
