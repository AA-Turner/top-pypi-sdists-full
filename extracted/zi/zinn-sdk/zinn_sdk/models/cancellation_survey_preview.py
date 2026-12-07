from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.cancellation_survey_preview_free_month import CancellationSurveyPreviewFreeMonth
    from ..models.cancellation_survey_preview_reasons_item import CancellationSurveyPreviewReasonsItem


T = TypeVar("T", bound="CancellationSurveyPreview")


@_attrs_define
class CancellationSurveyPreview:
    """
    Attributes:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        reasons (list[CancellationSurveyPreviewReasonsItem]):
        free_month (CancellationSurveyPreviewFreeMonth):
        monthly_value_minor (int): The plan's price per month in minor units.
        currency (str): ISO 4217 code.
    """

    subscription_id: UUID
    reasons: list[CancellationSurveyPreviewReasonsItem]
    free_month: CancellationSurveyPreviewFreeMonth
    monthly_value_minor: int
    currency: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        subscription_id = str(self.subscription_id)

        reasons = []
        for reasons_item_data in self.reasons:
            reasons_item = reasons_item_data.to_dict()
            reasons.append(reasons_item)

        free_month = self.free_month.to_dict()

        monthly_value_minor = self.monthly_value_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "subscription_id": subscription_id,
                "reasons": reasons,
                "free_month": free_month,
                "monthly_value_minor": monthly_value_minor,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.cancellation_survey_preview_free_month import CancellationSurveyPreviewFreeMonth  # noqa: PLC0415
        from ..models.cancellation_survey_preview_reasons_item import CancellationSurveyPreviewReasonsItem  # noqa: PLC0415

        d = dict(src_dict)
        subscription_id = UUID(d.pop("subscription_id"))

        reasons = []
        _reasons = d.pop("reasons")
        for reasons_item_data in _reasons:
            reasons_item = CancellationSurveyPreviewReasonsItem.from_dict(reasons_item_data)

            reasons.append(reasons_item)

        free_month = CancellationSurveyPreviewFreeMonth.from_dict(d.pop("free_month"))

        monthly_value_minor = d.pop("monthly_value_minor")

        currency = d.pop("currency")

        cancellation_survey_preview = cls(
            subscription_id=subscription_id,
            reasons=reasons,
            free_month=free_month,
            monthly_value_minor=monthly_value_minor,
            currency=currency,
        )

        cancellation_survey_preview.additional_properties = d
        return cancellation_survey_preview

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
