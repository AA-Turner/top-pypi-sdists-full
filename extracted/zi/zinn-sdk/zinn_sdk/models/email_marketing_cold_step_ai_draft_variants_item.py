from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_cold_step_ai_draft_variants_item_label import (
    EmailMarketingColdStepAiDraftVariantsItemLabel,
)

T = TypeVar("T", bound="EmailMarketingColdStepAiDraftVariantsItem")


@_attrs_define
class EmailMarketingColdStepAiDraftVariantsItem:
    """
    Attributes:
        label (EmailMarketingColdStepAiDraftVariantsItemLabel):
        subject (str): Empty on a follow-up that replies in the same thread.
        body (str): Plain text; merge fields such as {{first_name}} are kept.
    """

    label: EmailMarketingColdStepAiDraftVariantsItemLabel
    subject: str
    body: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        label = self.label.value

        subject = self.subject

        body = self.body

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "label": label,
                "subject": subject,
                "body": body,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        label = EmailMarketingColdStepAiDraftVariantsItemLabel(d.pop("label"))

        subject = d.pop("subject")

        body = d.pop("body")

        email_marketing_cold_step_ai_draft_variants_item = cls(
            label=label,
            subject=subject,
            body=body,
        )

        email_marketing_cold_step_ai_draft_variants_item.additional_properties = d
        return email_marketing_cold_step_ai_draft_variants_item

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
