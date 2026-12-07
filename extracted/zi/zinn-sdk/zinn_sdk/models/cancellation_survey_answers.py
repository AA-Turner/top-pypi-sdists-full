from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.cancellation_reason import CancellationReason
from ..types import UNSET, Unset

T = TypeVar("T", bound="CancellationSurveyAnswers")


@_attrs_define
class CancellationSurveyAnswers:
    """The exit survey sent with a cancel (DAY-0928).

    Attributes:
        reasons (list[CancellationReason]): One or more reasons; an empty list is refused (`REASONS_REQUIRED`).
        disliked (str | Unset): What the customer did not like (optional).
        could_have_done (str | Unset): What we could have done better (optional).
        accept_free_month (bool | Unset): Take the one free month instead of leaving (when the preview offers it).
            Default: False.
    """

    reasons: list[CancellationReason]
    disliked: str | Unset = UNSET
    could_have_done: str | Unset = UNSET
    accept_free_month: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        reasons = []
        for componentsschemas_cancellation_reason_list_item_data in self.reasons:
            componentsschemas_cancellation_reason_list_item = componentsschemas_cancellation_reason_list_item_data.value
            reasons.append(componentsschemas_cancellation_reason_list_item)

        disliked = self.disliked

        could_have_done = self.could_have_done

        accept_free_month = self.accept_free_month

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "reasons": reasons,
            }
        )
        if disliked is not UNSET:
            field_dict["disliked"] = disliked
        if could_have_done is not UNSET:
            field_dict["could_have_done"] = could_have_done
        if accept_free_month is not UNSET:
            field_dict["accept_free_month"] = accept_free_month

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        reasons = []
        _reasons = d.pop("reasons")
        for componentsschemas_cancellation_reason_list_item_data in _reasons:
            componentsschemas_cancellation_reason_list_item = CancellationReason(
                componentsschemas_cancellation_reason_list_item_data
            )

            reasons.append(componentsschemas_cancellation_reason_list_item)

        disliked = d.pop("disliked", UNSET)

        could_have_done = d.pop("could_have_done", UNSET)

        accept_free_month = d.pop("accept_free_month", UNSET)

        cancellation_survey_answers = cls(
            reasons=reasons,
            disliked=disliked,
            could_have_done=could_have_done,
            accept_free_month=accept_free_month,
        )

        cancellation_survey_answers.additional_properties = d
        return cancellation_survey_answers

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
