from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="EmailBounce")


@_attrs_define
class EmailBounce:
    """EMAILBOUNCE: when the bounce was recorded, and the trial facts of the organisations this person owns.
    `trial_pause_at`: a running trial is paused then (48 hours after the bounce) unless the address is fixed first.
    `trial_paused`: a trial is paused for the bounce now (fixing the address resumes it). `trial_ends_at`: a paused
    trial that reaches this date still bouncing is closed and its sites deleted. Family accounts and paying accounts are
    never paused.

        Attributes:
            since (datetime.datetime):
            trial_pause_at (datetime.datetime | None):
            trial_paused (bool):
            trial_ends_at (datetime.datetime | None):
    """

    since: datetime.datetime
    trial_pause_at: datetime.datetime | None
    trial_paused: bool
    trial_ends_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        since = self.since.isoformat()

        trial_pause_at: None | str
        if isinstance(self.trial_pause_at, datetime.datetime):
            trial_pause_at = self.trial_pause_at.isoformat()
        else:
            trial_pause_at = self.trial_pause_at

        trial_paused = self.trial_paused

        trial_ends_at: None | str
        if isinstance(self.trial_ends_at, datetime.datetime):
            trial_ends_at = self.trial_ends_at.isoformat()
        else:
            trial_ends_at = self.trial_ends_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "since": since,
                "trial_pause_at": trial_pause_at,
                "trial_paused": trial_paused,
                "trial_ends_at": trial_ends_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        since = datetime.datetime.fromisoformat(d.pop("since"))

        def _parse_trial_pause_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                trial_pause_at_type_0 = datetime.datetime.fromisoformat(data)

                return trial_pause_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        trial_pause_at = _parse_trial_pause_at(d.pop("trial_pause_at"))

        trial_paused = d.pop("trial_paused")

        def _parse_trial_ends_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                trial_ends_at_type_0 = datetime.datetime.fromisoformat(data)

                return trial_ends_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        trial_ends_at = _parse_trial_ends_at(d.pop("trial_ends_at"))

        email_bounce = cls(
            since=since,
            trial_pause_at=trial_pause_at,
            trial_paused=trial_paused,
            trial_ends_at=trial_ends_at,
        )

        email_bounce.additional_properties = d
        return email_bounce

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
