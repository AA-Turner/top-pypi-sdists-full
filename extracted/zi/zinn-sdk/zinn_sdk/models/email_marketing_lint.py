from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.email_marketing_lint_finding import EmailMarketingLintFinding


T = TypeVar("T", bound="EmailMarketingLint")


@_attrs_define
class EmailMarketingLint:
    """
    Attributes:
        campaign_id (UUID):
        findings (list[EmailMarketingLintFinding]):
        errors (int):
        warnings (int):
        infos (int):
    """

    campaign_id: UUID
    findings: list[EmailMarketingLintFinding]
    errors: int
    warnings: int
    infos: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        campaign_id = str(self.campaign_id)

        findings = []
        for findings_item_data in self.findings:
            findings_item = findings_item_data.to_dict()
            findings.append(findings_item)

        errors = self.errors

        warnings = self.warnings

        infos = self.infos

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "campaign_id": campaign_id,
                "findings": findings,
                "errors": errors,
                "warnings": warnings,
                "infos": infos,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_lint_finding import EmailMarketingLintFinding  # noqa: PLC0415

        d = dict(src_dict)
        campaign_id = UUID(d.pop("campaign_id"))

        findings = []
        _findings = d.pop("findings")
        for findings_item_data in _findings:
            findings_item = EmailMarketingLintFinding.from_dict(findings_item_data)

            findings.append(findings_item)

        errors = d.pop("errors")

        warnings = d.pop("warnings")

        infos = d.pop("infos")

        email_marketing_lint = cls(
            campaign_id=campaign_id,
            findings=findings,
            errors=errors,
            warnings=warnings,
            infos=infos,
        )

        email_marketing_lint.additional_properties = d
        return email_marketing_lint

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
