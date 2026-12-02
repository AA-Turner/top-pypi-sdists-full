from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_signup_email_check_decision import AdminSignupEmailCheckDecision
from ..models.admin_signup_email_check_path import AdminSignupEmailCheckPath
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminSignupEmailCheck")


@_attrs_define
class AdminSignupEmailCheck:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        email (str): Masked.
        domain (str):
        path (AdminSignupEmailCheckPath):
        decision (AdminSignupEmailCheckDecision):
        reason (str):
        vendor (str):
        status (str):
        sub_status (str):
        billed (bool):
        created_at (datetime.datetime):
        org_id (None | Unset | UUID):
    """

    id: UUID
    email: str
    domain: str
    path: AdminSignupEmailCheckPath
    decision: AdminSignupEmailCheckDecision
    reason: str
    vendor: str
    status: str
    sub_status: str
    billed: bool
    created_at: datetime.datetime
    org_id: None | Unset | UUID = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        email = self.email

        domain = self.domain

        path = self.path.value

        decision = self.decision.value

        reason = self.reason

        vendor = self.vendor

        status = self.status

        sub_status = self.sub_status

        billed = self.billed

        created_at = self.created_at.isoformat()

        org_id: None | str | Unset
        if isinstance(self.org_id, Unset):
            org_id = UNSET
        elif isinstance(self.org_id, UUID):
            org_id = str(self.org_id)
        else:
            org_id = self.org_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "email": email,
                "domain": domain,
                "path": path,
                "decision": decision,
                "reason": reason,
                "vendor": vendor,
                "status": status,
                "sub_status": sub_status,
                "billed": billed,
                "created_at": created_at,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        email = d.pop("email")

        domain = d.pop("domain")

        path = AdminSignupEmailCheckPath(d.pop("path"))

        decision = AdminSignupEmailCheckDecision(d.pop("decision"))

        reason = d.pop("reason")

        vendor = d.pop("vendor")

        status = d.pop("status")

        sub_status = d.pop("sub_status")

        billed = d.pop("billed")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_org_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                org_id_type_1 = UUID(data)

                return org_id_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        org_id = _parse_org_id(d.pop("org_id", UNSET))

        admin_signup_email_check = cls(
            id=id,
            email=email,
            domain=domain,
            path=path,
            decision=decision,
            reason=reason,
            vendor=vendor,
            status=status,
            sub_status=sub_status,
            billed=billed,
            created_at=created_at,
            org_id=org_id,
        )

        admin_signup_email_check.additional_properties = d
        return admin_signup_email_check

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
