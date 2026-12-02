from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.abuse_appeal_status import AbuseAppealStatus

T = TypeVar("T", bound="AdminAbuseAppeal")


@_attrs_define
class AdminAbuseAppeal:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (AbuseAppealStatus):
        message (str):
        decision_reason (str):
        created_at (datetime.datetime):
        decided_at (datetime.datetime | None):
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        report_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        site_domain (None | str):
        category (str):
        decided_by (str):
    """

    id: UUID
    status: AbuseAppealStatus
    message: str
    decision_reason: str
    created_at: datetime.datetime
    decided_at: datetime.datetime | None
    org_id: UUID
    report_id: UUID
    site_id: UUID
    site_domain: None | str
    category: str
    decided_by: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        status = self.status.value

        message = self.message

        decision_reason = self.decision_reason

        created_at = self.created_at.isoformat()

        decided_at: None | str
        if isinstance(self.decided_at, datetime.datetime):
            decided_at = self.decided_at.isoformat()
        else:
            decided_at = self.decided_at

        org_id = str(self.org_id)

        report_id = str(self.report_id)

        site_id = str(self.site_id)

        site_domain: None | str
        site_domain = self.site_domain

        category = self.category

        decided_by = self.decided_by

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "status": status,
                "message": message,
                "decision_reason": decision_reason,
                "created_at": created_at,
                "decided_at": decided_at,
                "org_id": org_id,
                "report_id": report_id,
                "site_id": site_id,
                "site_domain": site_domain,
                "category": category,
                "decided_by": decided_by,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        status = AbuseAppealStatus(d.pop("status"))

        message = d.pop("message")

        decision_reason = d.pop("decision_reason")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_decided_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                decided_at_type_0 = datetime.datetime.fromisoformat(data)

                return decided_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        decided_at = _parse_decided_at(d.pop("decided_at"))

        org_id = UUID(d.pop("org_id"))

        report_id = UUID(d.pop("report_id"))

        site_id = UUID(d.pop("site_id"))

        def _parse_site_domain(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        site_domain = _parse_site_domain(d.pop("site_domain"))

        category = d.pop("category")

        decided_by = d.pop("decided_by")

        admin_abuse_appeal = cls(
            id=id,
            status=status,
            message=message,
            decision_reason=decision_reason,
            created_at=created_at,
            decided_at=decided_at,
            org_id=org_id,
            report_id=report_id,
            site_id=site_id,
            site_domain=site_domain,
            category=category,
            decided_by=decided_by,
        )

        admin_abuse_appeal.additional_properties = d
        return admin_abuse_appeal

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
