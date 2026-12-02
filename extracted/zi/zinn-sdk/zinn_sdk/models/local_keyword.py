from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.local_keyword_frequency import LocalKeywordFrequency
from ..types import UNSET, Unset

T = TypeVar("T", bound="LocalKeyword")


@_attrs_define
class LocalKeyword:
    """
    Attributes:
        phrase (str):
        frequency (LocalKeywordFrequency | Unset): Omitted means the plan's own cadence.
    """

    phrase: str
    frequency: LocalKeywordFrequency | Unset = UNSET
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
        frequency: LocalKeywordFrequency | Unset
        if isinstance(_frequency, Unset):
            frequency = UNSET
        else:
            frequency = LocalKeywordFrequency(_frequency)

        local_keyword = cls(
            phrase=phrase,
            frequency=frequency,
        )

        local_keyword.additional_properties = d
        return local_keyword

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
