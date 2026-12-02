from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_lint_finding_code import EmailMarketingLintFindingCode
from ..models.email_marketing_lint_finding_severity import EmailMarketingLintFindingSeverity

if TYPE_CHECKING:
    from ..models.email_marketing_lint_finding_params import EmailMarketingLintFindingParams


T = TypeVar("T", bound="EmailMarketingLintFinding")


@_attrs_define
class EmailMarketingLintFinding:
    """
    Attributes:
        code (EmailMarketingLintFindingCode):
        severity (EmailMarketingLintFindingSeverity):
        field (str): The campaign field the finding is about (subject, subject_b, preheader, html, text,
            postal_address).
        params (EmailMarketingLintFindingParams): Values the message needs (length, max, host, tag, count, phrases,
            images, words, min_words, bytes).
    """

    code: EmailMarketingLintFindingCode
    severity: EmailMarketingLintFindingSeverity
    field: str
    params: EmailMarketingLintFindingParams
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code.value

        severity = self.severity.value

        field = self.field

        params = self.params.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "severity": severity,
                "field": field,
                "params": params,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_lint_finding_params import EmailMarketingLintFindingParams  # noqa: PLC0415

        d = dict(src_dict)
        code = EmailMarketingLintFindingCode(d.pop("code"))

        severity = EmailMarketingLintFindingSeverity(d.pop("severity"))

        field = d.pop("field")

        params = EmailMarketingLintFindingParams.from_dict(d.pop("params"))

        email_marketing_lint_finding = cls(
            code=code,
            severity=severity,
            field=field,
            params=params,
        )

        email_marketing_lint_finding.additional_properties = d
        return email_marketing_lint_finding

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
