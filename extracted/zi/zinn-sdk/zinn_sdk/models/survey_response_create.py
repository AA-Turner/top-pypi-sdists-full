from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.survey_answer import SurveyAnswer


T = TypeVar("T", bound="SurveyResponseCreate")


@_attrs_define
class SurveyResponseCreate:
    """
    Attributes:
        answers (list[SurveyAnswer]):
        org_id (str | Unset):
        distinct_id (str | Unset): The browser's analytics distinct id. ⛔ Without it the mirrored event attaches to a
            person who does not exist, and the join looks healthy and is empty.
        path (str | Unset):
    """

    answers: list[SurveyAnswer]
    org_id: str | Unset = UNSET
    distinct_id: str | Unset = UNSET
    path: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        answers = []
        for answers_item_data in self.answers:
            answers_item = answers_item_data.to_dict()
            answers.append(answers_item)

        org_id = self.org_id

        distinct_id = self.distinct_id

        path = self.path

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "answers": answers,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if distinct_id is not UNSET:
            field_dict["distinct_id"] = distinct_id
        if path is not UNSET:
            field_dict["path"] = path

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.survey_answer import SurveyAnswer  # noqa: PLC0415

        d = dict(src_dict)
        answers = []
        _answers = d.pop("answers")
        for answers_item_data in _answers:
            answers_item = SurveyAnswer.from_dict(answers_item_data)

            answers.append(answers_item)

        org_id = d.pop("org_id", UNSET)

        distinct_id = d.pop("distinct_id", UNSET)

        path = d.pop("path", UNSET)

        survey_response_create = cls(
            answers=answers,
            org_id=org_id,
            distinct_id=distinct_id,
            path=path,
        )

        survey_response_create.additional_properties = d
        return survey_response_create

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
