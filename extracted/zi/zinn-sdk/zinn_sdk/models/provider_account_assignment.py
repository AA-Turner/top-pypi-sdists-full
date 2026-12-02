from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.provider_account_assignment_subject_kind import ProviderAccountAssignmentSubjectKind

T = TypeVar("T", bound="ProviderAccountAssignment")


@_attrs_define
class ProviderAccountAssignment:
    """One placement: which subject the footprint balancer put on which provider account.

    Attributes:
        id (UUID):
        org_id (UUID):
        category (str):  Example: cdn.
        subject (str): The placed thing. A site id for site-scoped categories; for a zone-scoped one (`dns`,
            `registrar`) the `uuid5` of the zone name, which matches no site row.
        subject_kind (ProviderAccountAssignmentSubjectKind): How to read `subject`. Derived from the category, never
            from a lookup. Example: site.
        account_id (UUID):
        account_label (str):  Example: Zinn® Bunny CDN (PBN pool).
        vendor (str):  Example: bunnycdn.
        created_at (datetime.datetime):
    """

    id: UUID
    org_id: UUID
    category: str
    subject: str
    subject_kind: ProviderAccountAssignmentSubjectKind
    account_id: UUID
    account_label: str
    vendor: str
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        category = self.category

        subject = self.subject

        subject_kind = self.subject_kind.value

        account_id = str(self.account_id)

        account_label = self.account_label

        vendor = self.vendor

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "category": category,
                "subject": subject,
                "subject_kind": subject_kind,
                "account_id": account_id,
                "account_label": account_label,
                "vendor": vendor,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        category = d.pop("category")

        subject = d.pop("subject")

        subject_kind = ProviderAccountAssignmentSubjectKind(d.pop("subject_kind"))

        account_id = UUID(d.pop("account_id"))

        account_label = d.pop("account_label")

        vendor = d.pop("vendor")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        provider_account_assignment = cls(
            id=id,
            org_id=org_id,
            category=category,
            subject=subject,
            subject_kind=subject_kind,
            account_id=account_id,
            account_label=account_label,
            vendor=vendor,
            created_at=created_at,
        )

        provider_account_assignment.additional_properties = d
        return provider_account_assignment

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
