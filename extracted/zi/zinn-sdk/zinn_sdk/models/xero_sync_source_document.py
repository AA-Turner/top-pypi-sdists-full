from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.xero_sync_source_document_excluded_reason import XeroSyncSourceDocumentExcludedReason

T = TypeVar("T", bound="XeroSyncSourceDocument")


@_attrs_define
class XeroSyncSourceDocument:
    """
    Attributes:
        number (str):
        org_id (UUID):
        org_name (str): For a posting document, the buyer's legal name frozen on it; for an excluded one, the
            organisation's name.
        issue_date (datetime.date):
        country (str): ISO 3166-1 alpha-2 of the customer, or `Unknown`.
        currency (str):
        net_minor (int): Sum of the document's lines net of tax, in minor units.
        total_minor (int):
        is_credit_note (bool):
        reference (str): The summary document it posts under; empty when excluded.
        excluded_reason (XeroSyncSourceDocumentExcludedReason):
    """

    number: str
    org_id: UUID
    org_name: str
    issue_date: datetime.date
    country: str
    currency: str
    net_minor: int
    total_minor: int
    is_credit_note: bool
    reference: str
    excluded_reason: XeroSyncSourceDocumentExcludedReason
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        number = self.number

        org_id = str(self.org_id)

        org_name = self.org_name

        issue_date = self.issue_date.isoformat()

        country = self.country

        currency = self.currency

        net_minor = self.net_minor

        total_minor = self.total_minor

        is_credit_note = self.is_credit_note

        reference = self.reference

        excluded_reason = self.excluded_reason.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "number": number,
                "org_id": org_id,
                "org_name": org_name,
                "issue_date": issue_date,
                "country": country,
                "currency": currency,
                "net_minor": net_minor,
                "total_minor": total_minor,
                "is_credit_note": is_credit_note,
                "reference": reference,
                "excluded_reason": excluded_reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        number = d.pop("number")

        org_id = UUID(d.pop("org_id"))

        org_name = d.pop("org_name")

        issue_date = datetime.date.fromisoformat(d.pop("issue_date"))

        country = d.pop("country")

        currency = d.pop("currency")

        net_minor = d.pop("net_minor")

        total_minor = d.pop("total_minor")

        is_credit_note = d.pop("is_credit_note")

        reference = d.pop("reference")

        excluded_reason = XeroSyncSourceDocumentExcludedReason(d.pop("excluded_reason"))

        xero_sync_source_document = cls(
            number=number,
            org_id=org_id,
            org_name=org_name,
            issue_date=issue_date,
            country=country,
            currency=currency,
            net_minor=net_minor,
            total_minor=total_minor,
            is_credit_note=is_credit_note,
            reference=reference,
            excluded_reason=excluded_reason,
        )

        xero_sync_source_document.additional_properties = d
        return xero_sync_source_document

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
