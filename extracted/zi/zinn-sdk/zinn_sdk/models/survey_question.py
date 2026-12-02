from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.survey_question_scale import SurveyQuestionScale
from ..models.survey_question_type import SurveyQuestionType
from ..types import UNSET, Unset

T = TypeVar("T", bound="SurveyQuestion")


@_attrs_define
class SurveyQuestion:
    """One question. ⛔ `type` is a CLOSED set, deliberately narrower than the vendor's — we own the renderer now, and a
    type the dashboard cannot draw renders as an empty card that records a `survey shown` and cannot be answered.

        Attributes:
            type_ (SurveyQuestionType):
            question (str):
            description (str | Unset):
            choices (list[str] | Unset):
            scale (SurveyQuestionScale | Unset): `rating` only. Ignored by every other type.
            lower_bound_label (str | Unset):
            upper_bound_label (str | Unset):
            link (str | Unset):
            optional (bool | Unset):
    """

    type_: SurveyQuestionType
    question: str
    description: str | Unset = UNSET
    choices: list[str] | Unset = UNSET
    scale: SurveyQuestionScale | Unset = UNSET
    lower_bound_label: str | Unset = UNSET
    upper_bound_label: str | Unset = UNSET
    link: str | Unset = UNSET
    optional: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        type_ = self.type_.value

        question = self.question

        description = self.description

        choices: list[str] | Unset = UNSET
        if not isinstance(self.choices, Unset):
            choices = self.choices

        scale: int | Unset = UNSET
        if not isinstance(self.scale, Unset):
            scale = self.scale.value

        lower_bound_label = self.lower_bound_label

        upper_bound_label = self.upper_bound_label

        link = self.link

        optional = self.optional

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "type": type_,
                "question": question,
            }
        )
        if description is not UNSET:
            field_dict["description"] = description
        if choices is not UNSET:
            field_dict["choices"] = choices
        if scale is not UNSET:
            field_dict["scale"] = scale
        if lower_bound_label is not UNSET:
            field_dict["lower_bound_label"] = lower_bound_label
        if upper_bound_label is not UNSET:
            field_dict["upper_bound_label"] = upper_bound_label
        if link is not UNSET:
            field_dict["link"] = link
        if optional is not UNSET:
            field_dict["optional"] = optional

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        type_ = SurveyQuestionType(d.pop("type"))

        question = d.pop("question")

        description = d.pop("description", UNSET)

        choices = cast(list[str], d.pop("choices", UNSET))

        _scale = d.pop("scale", UNSET)
        scale: SurveyQuestionScale | Unset
        if isinstance(_scale, Unset):
            scale = UNSET
        else:
            scale = SurveyQuestionScale(_scale)

        lower_bound_label = d.pop("lower_bound_label", UNSET)

        upper_bound_label = d.pop("upper_bound_label", UNSET)

        link = d.pop("link", UNSET)

        optional = d.pop("optional", UNSET)

        survey_question = cls(
            type_=type_,
            question=question,
            description=description,
            choices=choices,
            scale=scale,
            lower_bound_label=lower_bound_label,
            upper_bound_label=upper_bound_label,
            link=link,
            optional=optional,
        )

        survey_question.additional_properties = d
        return survey_question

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
