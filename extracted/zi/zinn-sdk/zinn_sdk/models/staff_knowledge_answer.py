from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.staff_knowledge_answer_articles_item import StaffKnowledgeAnswerArticlesItem


T = TypeVar("T", bound="StaffKnowledgeAnswer")


@_attrs_define
class StaffKnowledgeAnswer:
    """
    Attributes:
        answer (str):
        sources (list[str]):
        articles (list[StaffKnowledgeAnswerArticlesItem]):
        model (str):
        input_tokens (int | Unset):
        output_tokens (int | Unset):
    """

    answer: str
    sources: list[str]
    articles: list[StaffKnowledgeAnswerArticlesItem]
    model: str
    input_tokens: int | Unset = UNSET
    output_tokens: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        answer = self.answer

        sources = self.sources

        articles = []
        for articles_item_data in self.articles:
            articles_item = articles_item_data.to_dict()
            articles.append(articles_item)

        model = self.model

        input_tokens = self.input_tokens

        output_tokens = self.output_tokens

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "answer": answer,
                "sources": sources,
                "articles": articles,
                "model": model,
            }
        )
        if input_tokens is not UNSET:
            field_dict["input_tokens"] = input_tokens
        if output_tokens is not UNSET:
            field_dict["output_tokens"] = output_tokens

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.staff_knowledge_answer_articles_item import StaffKnowledgeAnswerArticlesItem  # noqa: PLC0415

        d = dict(src_dict)
        answer = d.pop("answer")

        sources = cast(list[str], d.pop("sources"))

        articles = []
        _articles = d.pop("articles")
        for articles_item_data in _articles:
            articles_item = StaffKnowledgeAnswerArticlesItem.from_dict(articles_item_data)

            articles.append(articles_item)

        model = d.pop("model")

        input_tokens = d.pop("input_tokens", UNSET)

        output_tokens = d.pop("output_tokens", UNSET)

        staff_knowledge_answer = cls(
            answer=answer,
            sources=sources,
            articles=articles,
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
        )

        staff_knowledge_answer.additional_properties = d
        return staff_knowledge_answer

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
