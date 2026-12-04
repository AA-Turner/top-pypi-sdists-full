from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SurveyDismissalCreate")


@_attrs_define
class SurveyDismissalCreate:
    """
    Attributes:
        distinct_id (str): The browser's analytics distinct id: the person the dismissal is remembered for. Required,
            because a blank key would silence the survey for every unknown caller.
        org_id (str | Unset):
    """

    distinct_id: str
    org_id: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        distinct_id = self.distinct_id

        org_id = self.org_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "distinct_id": distinct_id,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        distinct_id = d.pop("distinct_id")

        org_id = d.pop("org_id", UNSET)

        survey_dismissal_create = cls(
            distinct_id=distinct_id,
            org_id=org_id,
        )

        survey_dismissal_create.additional_properties = d
        return survey_dismissal_create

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
