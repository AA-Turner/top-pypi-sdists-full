from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="EmailAiReadinessReportResponse200")


@_attrs_define
class EmailAiReadinessReportResponse200:
    """
    Attributes:
        sent (bool):
        saved_for_marketing (bool):
    """

    sent: bool
    saved_for_marketing: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        sent = self.sent

        saved_for_marketing = self.saved_for_marketing

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "sent": sent,
                "saved_for_marketing": saved_for_marketing,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        sent = d.pop("sent")

        saved_for_marketing = d.pop("saved_for_marketing")

        email_ai_readiness_report_response_200 = cls(
            sent=sent,
            saved_for_marketing=saved_for_marketing,
        )

        email_ai_readiness_report_response_200.additional_properties = d
        return email_ai_readiness_report_response_200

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
