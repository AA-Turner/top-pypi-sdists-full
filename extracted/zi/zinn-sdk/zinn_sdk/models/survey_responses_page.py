from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.survey_response_row import SurveyResponseRow
    from ..models.survey_response_summary import SurveyResponseSummary


T = TypeVar("T", bound="SurveyResponsesPage")


@_attrs_define
class SurveyResponsesPage:
    """
    Attributes:
        total (int): The UNPAGED total, so the screen can say what it truncated.
        offset (int):
        limit (int):
        summary (list[SurveyResponseSummary]): Per-question tallies for the choice questions. Free text is excluded.
        responses (list[SurveyResponseRow]):
    """

    total: int
    offset: int
    limit: int
    summary: list[SurveyResponseSummary]
    responses: list[SurveyResponseRow]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        total = self.total

        offset = self.offset

        limit = self.limit

        summary = []
        for summary_item_data in self.summary:
            summary_item = summary_item_data.to_dict()
            summary.append(summary_item)

        responses = []
        for responses_item_data in self.responses:
            responses_item = responses_item_data.to_dict()
            responses.append(responses_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "total": total,
                "offset": offset,
                "limit": limit,
                "summary": summary,
                "responses": responses,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.survey_response_row import SurveyResponseRow  # noqa: PLC0415
        from ..models.survey_response_summary import SurveyResponseSummary  # noqa: PLC0415

        d = dict(src_dict)
        total = d.pop("total")

        offset = d.pop("offset")

        limit = d.pop("limit")

        summary = []
        _summary = d.pop("summary")
        for summary_item_data in _summary:
            summary_item = SurveyResponseSummary.from_dict(summary_item_data)

            summary.append(summary_item)

        responses = []
        _responses = d.pop("responses")
        for responses_item_data in _responses:
            responses_item = SurveyResponseRow.from_dict(responses_item_data)

            responses.append(responses_item)

        survey_responses_page = cls(
            total=total,
            offset=offset,
            limit=limit,
            summary=summary,
            responses=responses,
        )

        survey_responses_page.additional_properties = d
        return survey_responses_page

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
