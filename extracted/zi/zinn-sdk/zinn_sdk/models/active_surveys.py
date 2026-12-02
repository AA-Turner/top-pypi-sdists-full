from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.active_surveys_reason import ActiveSurveysReason

if TYPE_CHECKING:
    from ..models.survey import Survey


T = TypeVar("T", bound="ActiveSurveys")


@_attrs_define
class ActiveSurveys:
    """⛔ `available: false` with an empty list is NOT the same fact as an empty list on its own. The first means we could
    not read; the second means every survey is archived.

        Attributes:
            available (bool):
            reason (ActiveSurveysReason):
            surveys (list[Survey]):
    """

    available: bool
    reason: ActiveSurveysReason
    surveys: list[Survey]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        available = self.available

        reason = self.reason.value

        surveys = []
        for surveys_item_data in self.surveys:
            surveys_item = surveys_item_data.to_dict()
            surveys.append(surveys_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "available": available,
                "reason": reason,
                "surveys": surveys,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.survey import Survey  # noqa: PLC0415

        d = dict(src_dict)
        available = d.pop("available")

        reason = ActiveSurveysReason(d.pop("reason"))

        surveys = []
        _surveys = d.pop("surveys")
        for surveys_item_data in _surveys:
            surveys_item = Survey.from_dict(surveys_item_data)

            surveys.append(surveys_item)

        active_surveys = cls(
            available=available,
            reason=reason,
            surveys=surveys,
        )

        active_surveys.additional_properties = d
        return active_surveys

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
