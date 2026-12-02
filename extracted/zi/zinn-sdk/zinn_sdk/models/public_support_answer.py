from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.public_support_answer_articles_item import PublicSupportAnswerArticlesItem
    from ..models.ticket_deflection_answer import TicketDeflectionAnswer


T = TypeVar("T", bound="PublicSupportAnswer")


@_attrs_define
class PublicSupportAnswer:
    """
    Attributes:
        deflection_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        answer (TicketDeflectionAnswer): The AI answer in front of the ticket form (s1014 L39). ⛔ Never blocks the
            ticket: the form always offers "Still need help? Send it to the team" beside it.
        articles (list[PublicSupportAnswerArticlesItem]): Published help articles matching the question, in the
            visitor's language.
    """

    deflection_id: UUID
    answer: TicketDeflectionAnswer
    articles: list[PublicSupportAnswerArticlesItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        deflection_id = str(self.deflection_id)

        answer = self.answer.to_dict()

        articles = []
        for articles_item_data in self.articles:
            articles_item = articles_item_data.to_dict()
            articles.append(articles_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "deflection_id": deflection_id,
                "answer": answer,
                "articles": articles,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.public_support_answer_articles_item import PublicSupportAnswerArticlesItem  # noqa: PLC0415
        from ..models.ticket_deflection_answer import TicketDeflectionAnswer  # noqa: PLC0415

        d = dict(src_dict)
        deflection_id = UUID(d.pop("deflection_id"))

        answer = TicketDeflectionAnswer.from_dict(d.pop("answer"))

        articles = []
        _articles = d.pop("articles")
        for articles_item_data in _articles:
            articles_item = PublicSupportAnswerArticlesItem.from_dict(articles_item_data)

            articles.append(articles_item)

        public_support_answer = cls(
            deflection_id=deflection_id,
            answer=answer,
            articles=articles,
        )

        public_support_answer.additional_properties = d
        return public_support_answer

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
