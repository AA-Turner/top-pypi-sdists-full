from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SurveyResponseAck")


@_attrs_define
class SurveyResponseAck:
    """
    Attributes:
        recorded (bool):
        duplicate (bool): True when this person had already answered. ⛔ Reported as a success, not a conflict — the
            commonest cause is a retry after a dropped connection, and telling the customer it failed makes them answer
            again.
        id (str | Unset):
    """

    recorded: bool
    duplicate: bool
    id: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        recorded = self.recorded

        duplicate = self.duplicate

        id = self.id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "recorded": recorded,
                "duplicate": duplicate,
            }
        )
        if id is not UNSET:
            field_dict["id"] = id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        recorded = d.pop("recorded")

        duplicate = d.pop("duplicate")

        id = d.pop("id", UNSET)

        survey_response_ack = cls(
            recorded=recorded,
            duplicate=duplicate,
            id=id,
        )

        survey_response_ack.additional_properties = d
        return survey_response_ack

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
