from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.get_site_word_press_search_replace_response_200_last_type_0_outcome import (
    GetSiteWordPressSearchReplaceResponse200LastType0Outcome,
)

T = TypeVar("T", bound="GetSiteWordPressSearchReplaceResponse200LastType0")


@_attrs_define
class GetSiteWordPressSearchReplaceResponse200LastType0:
    """
    Attributes:
        outcome (GetSiteWordPressSearchReplaceResponse200LastType0Outcome):
        finished_at (datetime.datetime):
        replacements (int | None):
    """

    outcome: GetSiteWordPressSearchReplaceResponse200LastType0Outcome
    finished_at: datetime.datetime
    replacements: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        outcome = self.outcome.value

        finished_at = self.finished_at.isoformat()

        replacements: int | None
        replacements = self.replacements

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "outcome": outcome,
                "finished_at": finished_at,
                "replacements": replacements,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        outcome = GetSiteWordPressSearchReplaceResponse200LastType0Outcome(d.pop("outcome"))

        finished_at = datetime.datetime.fromisoformat(d.pop("finished_at"))

        def _parse_replacements(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        replacements = _parse_replacements(d.pop("replacements"))

        get_site_word_press_search_replace_response_200_last_type_0 = cls(
            outcome=outcome,
            finished_at=finished_at,
            replacements=replacements,
        )

        get_site_word_press_search_replace_response_200_last_type_0.additional_properties = d
        return get_site_word_press_search_replace_response_200_last_type_0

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
