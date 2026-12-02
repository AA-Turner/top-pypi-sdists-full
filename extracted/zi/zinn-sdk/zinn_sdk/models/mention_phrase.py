from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.mention_phrase_frequency import MentionPhraseFrequency
from ..types import UNSET, Unset

T = TypeVar("T", bound="MentionPhrase")


@_attrs_define
class MentionPhrase:
    """One phrase to listen for across the public web, and how often. The phrase is matched as a PHRASE, not as loose words
    — "acme widgets" finds pages containing those two words together.

        Attributes:
            phrase (str):
            frequency (MentionPhraseFrequency | Unset): How often this phrase is checked. Each check counts against the
                plan's monthly checks; a schedule that would plan more checks a month than the plan includes is refused (daily
                counts as 30, weekly as 4.34, monthly as 1). Default: MentionPhraseFrequency.WEEKLY.
    """

    phrase: str
    frequency: MentionPhraseFrequency | Unset = MentionPhraseFrequency.WEEKLY
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        phrase = self.phrase

        frequency: str | Unset = UNSET
        if not isinstance(self.frequency, Unset):
            frequency = self.frequency.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "phrase": phrase,
            }
        )
        if frequency is not UNSET:
            field_dict["frequency"] = frequency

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

        mention_phrase = cls(
            phrase=phrase,
            frequency=frequency,
        )

        mention_phrase.additional_properties = d
        return mention_phrase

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
