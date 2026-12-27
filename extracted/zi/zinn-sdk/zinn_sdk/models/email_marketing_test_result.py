from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_test_result_outcome import EmailMarketingTestResultOutcome

T = TypeVar("T", bound="EmailMarketingTestResult")


@_attrs_define
class EmailMarketingTestResult:
    """
    Attributes:
        outcome (EmailMarketingTestResultOutcome): `unknown` means the message was handed to the mail provider and no
            answer came back. It may have arrived, so it is never sent a second time by itself.
        detail (str):
    """

    outcome: EmailMarketingTestResultOutcome
    detail: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        outcome = self.outcome.value

        detail = self.detail

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "outcome": outcome,
                "detail": detail,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        outcome = EmailMarketingTestResultOutcome(d.pop("outcome"))

        detail = d.pop("detail")

        email_marketing_test_result = cls(
            outcome=outcome,
            detail=detail,
        )

        email_marketing_test_result.additional_properties = d
        return email_marketing_test_result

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
