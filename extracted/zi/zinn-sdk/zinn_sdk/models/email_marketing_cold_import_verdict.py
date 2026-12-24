from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_cold_import_verdict_verdict import EmailMarketingColdImportVerdictVerdict

T = TypeVar("T", bound="EmailMarketingColdImportVerdict")


@_attrs_define
class EmailMarketingColdImportVerdict:
    """
    Attributes:
        row (int): The row's position in the file, from 0.
        email (str):
        verdict (EmailMarketingColdImportVerdictVerdict): Why the row was refused. `overAllowance` = a NEW lead past the
            Cold Outreach plan's active-lead allowance (`cold_leads`); updates to leads already held are never refused.
            `ownDomain` = an address at one of the org's own sending domains (or one of our own brands): a box of ours,
            never a prospect. `suppressed` = unsubscribed, complained, or on the org's or the platform's suppression list.
        country (str):
    """

    row: int
    email: str
    verdict: EmailMarketingColdImportVerdictVerdict
    country: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        row = self.row

        email = self.email

        verdict = self.verdict.value

        country = self.country

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "row": row,
                "email": email,
                "verdict": verdict,
                "country": country,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        row = d.pop("row")

        email = d.pop("email")

        verdict = EmailMarketingColdImportVerdictVerdict(d.pop("verdict"))

        country = d.pop("country")

        email_marketing_cold_import_verdict = cls(
            row=row,
            email=email,
            verdict=verdict,
            country=country,
        )

        email_marketing_cold_import_verdict.additional_properties = d
        return email_marketing_cold_import_verdict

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
