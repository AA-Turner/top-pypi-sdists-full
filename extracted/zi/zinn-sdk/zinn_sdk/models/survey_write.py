from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.survey_question import SurveyQuestion
    from ..models.survey_targeting import SurveyTargeting


T = TypeVar("T", bound="SurveyWrite")


@_attrs_define
class SurveyWrite:
    """
    Attributes:
        name (str):
        questions (list[SurveyQuestion]):
        description (str | Unset):
        targeting (SurveyTargeting | Unset): WHERE and WHEN a survey appears — the owner's *"decide which pages they pop
            up on"*. Stored inside the vendor's record but evaluated entirely by us.
        launch (bool | Unset): Start it now. ⛔ Defaults to FALSE: a survey that went live on Save would put a half-
            written question in front of every customer, and the undo is a customer having already read it.
    """

    name: str
    questions: list[SurveyQuestion]
    description: str | Unset = UNSET
    targeting: SurveyTargeting | Unset = UNSET
    launch: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        questions = []
        for questions_item_data in self.questions:
            questions_item = questions_item_data.to_dict()
            questions.append(questions_item)

        description = self.description

        targeting: dict[str, Any] | Unset = UNSET
        if not isinstance(self.targeting, Unset):
            targeting = self.targeting.to_dict()

        launch = self.launch

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "questions": questions,
            }
        )
        if description is not UNSET:
            field_dict["description"] = description
        if targeting is not UNSET:
            field_dict["targeting"] = targeting
        if launch is not UNSET:
            field_dict["launch"] = launch

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.survey_question import SurveyQuestion  # noqa: PLC0415
        from ..models.survey_targeting import SurveyTargeting  # noqa: PLC0415

        d = dict(src_dict)
        name = d.pop("name")

        questions = []
        _questions = d.pop("questions")
        for questions_item_data in _questions:
            questions_item = SurveyQuestion.from_dict(questions_item_data)

            questions.append(questions_item)

        description = d.pop("description", UNSET)

        _targeting = d.pop("targeting", UNSET)
        targeting: SurveyTargeting | Unset
        if isinstance(_targeting, Unset):
            targeting = UNSET
        else:
            targeting = SurveyTargeting.from_dict(_targeting)

        launch = d.pop("launch", UNSET)

        survey_write = cls(
            name=name,
            questions=questions,
            description=description,
            targeting=targeting,
            launch=launch,
        )

        survey_write.additional_properties = d
        return survey_write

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
