from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SurveyAnswer")


@_attrs_define
class SurveyAnswer:
    """
    Attributes:
        answer (float | list[str] | str): A string, a number, or a flat array of strings. ⛔ Nested objects are refused:
            they are an arbitrary blob on our primary database from an authenticated client, and unreadable in the
            spreadsheet the export exists for.
        question (str | Unset): The question AS ASKED, copied rather than resolved later — a rename must not relabel a
            year of history.
        type_ (str | Unset):
    """

    answer: float | list[str] | str
    question: str | Unset = UNSET
    type_: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        answer: float | list[str] | str
        if isinstance(self.answer, list):
            answer = self.answer

        else:
            answer = self.answer

        question = self.question

        type_ = self.type_

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "answer": answer,
            }
        )
        if question is not UNSET:
            field_dict["question"] = question
        if type_ is not UNSET:
            field_dict["type"] = type_

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_answer(data: object) -> float | list[str] | str:
            try:
                if not isinstance(data, list):
                    raise TypeError()
                answer_type_2 = cast(list[str], data)

                return answer_type_2
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(float | list[str] | str, data)

        answer = _parse_answer(d.pop("answer"))

        question = d.pop("question", UNSET)

        type_ = d.pop("type", UNSET)

        survey_answer = cls(
            answer=answer,
            question=question,
            type_=type_,
        )

        survey_answer.additional_properties = d
        return survey_answer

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
