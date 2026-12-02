from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.survey_answer import SurveyAnswer


T = TypeVar("T", bound="SurveyResponseRow")


@_attrs_define
class SurveyResponseRow:
    """
    Attributes:
        id (str):
        org_id (str):
        created_at (datetime.datetime):
        answers (list[SurveyAnswer]):
        path (str | Unset):
        surface (str | Unset):
    """

    id: str
    org_id: str
    created_at: datetime.datetime
    answers: list[SurveyAnswer]
    path: str | Unset = UNSET
    surface: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        org_id = self.org_id

        created_at = self.created_at.isoformat()

        answers = []
        for answers_item_data in self.answers:
            answers_item = answers_item_data.to_dict()
            answers.append(answers_item)

        path = self.path

        surface = self.surface

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "created_at": created_at,
                "answers": answers,
            }
        )
        if path is not UNSET:
            field_dict["path"] = path
        if surface is not UNSET:
            field_dict["surface"] = surface

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.survey_answer import SurveyAnswer  # noqa: PLC0415

        d = dict(src_dict)
        id = d.pop("id")

        org_id = d.pop("org_id")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        answers = []
        _answers = d.pop("answers")
        for answers_item_data in _answers:
            answers_item = SurveyAnswer.from_dict(answers_item_data)

            answers.append(answers_item)

        path = d.pop("path", UNSET)

        surface = d.pop("surface", UNSET)

        survey_response_row = cls(
            id=id,
            org_id=org_id,
            created_at=created_at,
            answers=answers,
            path=path,
            surface=surface,
        )

        survey_response_row.additional_properties = d
        return survey_response_row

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
