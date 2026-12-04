from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.public_cart_item_brief_type_0_answers import PublicCartItemBriefType0Answers
    from ..models.public_cart_item_brief_type_0_questions_item import PublicCartItemBriefType0QuestionsItem


T = TypeVar("T", bound="PublicCartItemBriefType0")


@_attrs_define
class PublicCartItemBriefType0:
    """P5-140 (g): a `marketplace_package` line's brief, asked in the basket BEFORE payment. `questions` in the `?locale=`
    language (the listing type's then the seller's, the document the sale freezes), `answers` stored for this basket,
    and `missing` = a required question is unanswered (checkout refuses until it is not). Null on every other line and
    on a package that asks nothing.

        Attributes:
            questions (list[PublicCartItemBriefType0QuestionsItem]):
            answers (PublicCartItemBriefType0Answers):
            missing (bool):
    """

    questions: list[PublicCartItemBriefType0QuestionsItem]
    answers: PublicCartItemBriefType0Answers
    missing: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        questions = []
        for questions_item_data in self.questions:
            questions_item = questions_item_data.to_dict()
            questions.append(questions_item)

        answers = self.answers.to_dict()

        missing = self.missing

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "questions": questions,
                "answers": answers,
                "missing": missing,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.public_cart_item_brief_type_0_answers import PublicCartItemBriefType0Answers  # noqa: PLC0415
        from ..models.public_cart_item_brief_type_0_questions_item import PublicCartItemBriefType0QuestionsItem  # noqa: PLC0415

        d = dict(src_dict)
        questions = []
        _questions = d.pop("questions")
        for questions_item_data in _questions:
            questions_item = PublicCartItemBriefType0QuestionsItem.from_dict(questions_item_data)

            questions.append(questions_item)

        answers = PublicCartItemBriefType0Answers.from_dict(d.pop("answers"))

        missing = d.pop("missing")

        public_cart_item_brief_type_0 = cls(
            questions=questions,
            answers=answers,
            missing=missing,
        )

        public_cart_item_brief_type_0.additional_properties = d
        return public_cart_item_brief_type_0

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
