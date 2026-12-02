from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.survey_question import SurveyQuestion
    from ..models.survey_targeting import SurveyTargeting


T = TypeVar("T", bound="Survey")


@_attrs_define
class Survey:
    """
    Attributes:
        id (str):
        name (str):
        archived (bool):
        running (bool): Launched, not stopped, not archived.
        questions (list[SurveyQuestion]):
        description (str | Unset):
        start_date (None | str | Unset):
        end_date (None | str | Unset):
        response_count (int | Unset): How many answers WE hold for it. ⛔ Ours, not the vendor's — the number on the
            screen and the rows in the CSV must be the same number (§2.52).
        targeting (SurveyTargeting | Unset): WHERE and WHEN a survey appears — the owner's *"decide which pages they pop
            up on"*. Stored inside the vendor's record but evaluated entirely by us.
    """

    id: str
    name: str
    archived: bool
    running: bool
    questions: list[SurveyQuestion]
    description: str | Unset = UNSET
    start_date: None | str | Unset = UNSET
    end_date: None | str | Unset = UNSET
    response_count: int | Unset = UNSET
    targeting: SurveyTargeting | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        name = self.name

        archived = self.archived

        running = self.running

        questions = []
        for questions_item_data in self.questions:
            questions_item = questions_item_data.to_dict()
            questions.append(questions_item)

        description = self.description

        start_date: None | str | Unset
        if isinstance(self.start_date, Unset):
            start_date = UNSET
        else:
            start_date = self.start_date

        end_date: None | str | Unset
        if isinstance(self.end_date, Unset):
            end_date = UNSET
        else:
            end_date = self.end_date

        response_count = self.response_count

        targeting: dict[str, Any] | Unset = UNSET
        if not isinstance(self.targeting, Unset):
            targeting = self.targeting.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "archived": archived,
                "running": running,
                "questions": questions,
            }
        )
        if description is not UNSET:
            field_dict["description"] = description
        if start_date is not UNSET:
            field_dict["start_date"] = start_date
        if end_date is not UNSET:
            field_dict["end_date"] = end_date
        if response_count is not UNSET:
            field_dict["response_count"] = response_count
        if targeting is not UNSET:
            field_dict["targeting"] = targeting

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.survey_question import SurveyQuestion  # noqa: PLC0415
        from ..models.survey_targeting import SurveyTargeting  # noqa: PLC0415

        d = dict(src_dict)
        id = d.pop("id")

        name = d.pop("name")

        archived = d.pop("archived")

        running = d.pop("running")

        questions = []
        _questions = d.pop("questions")
        for questions_item_data in _questions:
            questions_item = SurveyQuestion.from_dict(questions_item_data)

            questions.append(questions_item)

        description = d.pop("description", UNSET)

        def _parse_start_date(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        start_date = _parse_start_date(d.pop("start_date", UNSET))

        def _parse_end_date(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        end_date = _parse_end_date(d.pop("end_date", UNSET))

        response_count = d.pop("response_count", UNSET)

        _targeting = d.pop("targeting", UNSET)
        targeting: SurveyTargeting | Unset
        if isinstance(_targeting, Unset):
            targeting = UNSET
        else:
            targeting = SurveyTargeting.from_dict(_targeting)

        survey = cls(
            id=id,
            name=name,
            archived=archived,
            running=running,
            questions=questions,
            description=description,
            start_date=start_date,
            end_date=end_date,
            response_count=response_count,
            targeting=targeting,
        )

        survey.additional_properties = d
        return survey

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
