from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.survey_response_summary_counts_item import SurveyResponseSummaryCountsItem


T = TypeVar("T", bound="SurveyResponseSummary")


@_attrs_define
class SurveyResponseSummary:
    """
    Attributes:
        question (str):
        counts (list[SurveyResponseSummaryCountsItem]):
    """

    question: str
    counts: list[SurveyResponseSummaryCountsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        question = self.question

        counts = []
        for counts_item_data in self.counts:
            counts_item = counts_item_data.to_dict()
            counts.append(counts_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "question": question,
                "counts": counts,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.survey_response_summary_counts_item import SurveyResponseSummaryCountsItem  # noqa: PLC0415

        d = dict(src_dict)
        question = d.pop("question")

        counts = []
        _counts = d.pop("counts")
        for counts_item_data in _counts:
            counts_item = SurveyResponseSummaryCountsItem.from_dict(counts_item_data)

            counts.append(counts_item)

        survey_response_summary = cls(
            question=question,
            counts=counts,
        )

        survey_response_summary.additional_properties = d
        return survey_response_summary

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
