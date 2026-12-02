from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.mention_phrase_frequency import MentionPhraseFrequency
from ..types import UNSET, Unset

T = TypeVar("T", bound="MentionPhraseState")


@_attrs_define
class MentionPhraseState:
    """
    Attributes:
        phrase (str):
        frequency (MentionPhraseFrequency | Unset): How often this phrase is checked. Each check counts against the
            plan's monthly checks; a schedule that would plan more checks a month than the plan includes is refused (daily
            counts as 30, weekly as 4.34, monthly as 1). Default: MentionPhraseFrequency.WEEKLY.
        next_check_at (datetime.datetime | None | Unset): When the next scheduled check runs. `null` means on the next
            sweep.
        last_checked_at (datetime.datetime | None | Unset): When this phrase was last checked. `null` means never —
            which is not the same as "checked and nobody mentions you".
    """

    phrase: str
    frequency: MentionPhraseFrequency | Unset = MentionPhraseFrequency.WEEKLY
    next_check_at: datetime.datetime | None | Unset = UNSET
    last_checked_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        phrase = self.phrase

        frequency: str | Unset = UNSET
        if not isinstance(self.frequency, Unset):
            frequency = self.frequency.value

        next_check_at: None | str | Unset
        if isinstance(self.next_check_at, Unset):
            next_check_at = UNSET
        elif isinstance(self.next_check_at, datetime.datetime):
            next_check_at = self.next_check_at.isoformat()
        else:
            next_check_at = self.next_check_at

        last_checked_at: None | str | Unset
        if isinstance(self.last_checked_at, Unset):
            last_checked_at = UNSET
        elif isinstance(self.last_checked_at, datetime.datetime):
            last_checked_at = self.last_checked_at.isoformat()
        else:
            last_checked_at = self.last_checked_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "phrase": phrase,
            }
        )
        if frequency is not UNSET:
            field_dict["frequency"] = frequency
        if next_check_at is not UNSET:
            field_dict["next_check_at"] = next_check_at
        if last_checked_at is not UNSET:
            field_dict["last_checked_at"] = last_checked_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        phrase = d.pop("phrase")

        _frequency = d.pop("frequency", UNSET)
        frequency: MentionPhraseFrequency | Unset
        if isinstance(_frequency, Unset):
            frequency = UNSET
        else:
            frequency = MentionPhraseFrequency(_frequency)

        def _parse_next_check_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                next_check_at_type_0 = datetime.datetime.fromisoformat(data)

                return next_check_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        next_check_at = _parse_next_check_at(d.pop("next_check_at", UNSET))

        def _parse_last_checked_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_checked_at = _parse_last_checked_at(d.pop("last_checked_at", UNSET))

        mention_phrase_state = cls(
            phrase=phrase,
            frequency=frequency,
            next_check_at=next_check_at,
            last_checked_at=last_checked_at,
        )

        mention_phrase_state.additional_properties = d
        return mention_phrase_state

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
