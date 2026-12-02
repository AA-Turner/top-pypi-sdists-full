from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_trial_attempt_decision import AdminTrialAttemptDecision
from ..models.admin_trial_attempt_path import AdminTrialAttemptPath
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_trial_guard_org_ref import AdminTrialGuardOrgRef
    from ..models.admin_trial_guard_reason import AdminTrialGuardReason


T = TypeVar("T", bound="AdminTrialAttempt")


@_attrs_define
class AdminTrialAttempt:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        created_at (datetime.datetime):
        path (AdminTrialAttemptPath):
        decision (AdminTrialAttemptDecision):
        repeats (int):
        reasons (list[AdminTrialGuardReason]):
        org_id (None | Unset | UUID): Null for a guest refused before an account existed.
        org (AdminTrialGuardOrgRef | None | Unset):
        updated_at (datetime.datetime | Unset):
        plan_code (str | Unset):
        template_code (str | Unset):
        allowed_at (datetime.datetime | None | Unset):
        allowed_by (str | Unset):
        allow_note (str | Unset):
    """

    id: UUID
    created_at: datetime.datetime
    path: AdminTrialAttemptPath
    decision: AdminTrialAttemptDecision
    repeats: int
    reasons: list[AdminTrialGuardReason]
    org_id: None | Unset | UUID = UNSET
    org: AdminTrialGuardOrgRef | None | Unset = UNSET
    updated_at: datetime.datetime | Unset = UNSET
    plan_code: str | Unset = UNSET
    template_code: str | Unset = UNSET
    allowed_at: datetime.datetime | None | Unset = UNSET
    allowed_by: str | Unset = UNSET
    allow_note: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.admin_trial_guard_org_ref import AdminTrialGuardOrgRef  # noqa: PLC0415

        id = str(self.id)

        created_at = self.created_at.isoformat()

        path = self.path.value

        decision = self.decision.value

        repeats = self.repeats

        reasons = []
        for reasons_item_data in self.reasons:
            reasons_item = reasons_item_data.to_dict()
            reasons.append(reasons_item)

        org_id: None | str | Unset
        if isinstance(self.org_id, Unset):
            org_id = UNSET
        elif isinstance(self.org_id, UUID):
            org_id = str(self.org_id)
        else:
            org_id = self.org_id

        org: dict[str, Any] | None | Unset
        if isinstance(self.org, Unset):
            org = UNSET
        elif isinstance(self.org, AdminTrialGuardOrgRef):
            org = self.org.to_dict()
        else:
            org = self.org

        updated_at: str | Unset = UNSET
        if not isinstance(self.updated_at, Unset):
            updated_at = self.updated_at.isoformat()

        plan_code = self.plan_code

        template_code = self.template_code

        allowed_at: None | str | Unset
        if isinstance(self.allowed_at, Unset):
            allowed_at = UNSET
        elif isinstance(self.allowed_at, datetime.datetime):
            allowed_at = self.allowed_at.isoformat()
        else:
            allowed_at = self.allowed_at

        allowed_by = self.allowed_by

        allow_note = self.allow_note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "created_at": created_at,
                "path": path,
                "decision": decision,
                "repeats": repeats,
                "reasons": reasons,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if org is not UNSET:
            field_dict["org"] = org
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at
        if plan_code is not UNSET:
            field_dict["plan_code"] = plan_code
        if template_code is not UNSET:
            field_dict["template_code"] = template_code
        if allowed_at is not UNSET:
            field_dict["allowed_at"] = allowed_at
        if allowed_by is not UNSET:
            field_dict["allowed_by"] = allowed_by
        if allow_note is not UNSET:
            field_dict["allow_note"] = allow_note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_trial_guard_org_ref import AdminTrialGuardOrgRef  # noqa: PLC0415
        from ..models.admin_trial_guard_reason import AdminTrialGuardReason  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        path = AdminTrialAttemptPath(d.pop("path"))

        decision = AdminTrialAttemptDecision(d.pop("decision"))

        repeats = d.pop("repeats")

        reasons = []
        _reasons = d.pop("reasons")
        for reasons_item_data in _reasons:
            reasons_item = AdminTrialGuardReason.from_dict(reasons_item_data)

            reasons.append(reasons_item)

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

        def _parse_org(data: object) -> AdminTrialGuardOrgRef | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                org_type_1 = AdminTrialGuardOrgRef.from_dict(data)

                return org_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdminTrialGuardOrgRef | None | Unset, data)

        org = _parse_org(d.pop("org", UNSET))

        _updated_at = d.pop("updated_at", UNSET)
        updated_at: datetime.datetime | Unset
        if isinstance(_updated_at, Unset):
            updated_at = UNSET
        else:
            updated_at = datetime.datetime.fromisoformat(_updated_at)

        plan_code = d.pop("plan_code", UNSET)

        template_code = d.pop("template_code", UNSET)

        def _parse_allowed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                allowed_at_type_0 = datetime.datetime.fromisoformat(data)

                return allowed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        allowed_at = _parse_allowed_at(d.pop("allowed_at", UNSET))

        allowed_by = d.pop("allowed_by", UNSET)

        allow_note = d.pop("allow_note", UNSET)

        admin_trial_attempt = cls(
            id=id,
            created_at=created_at,
            path=path,
            decision=decision,
            repeats=repeats,
            reasons=reasons,
            org_id=org_id,
            org=org,
            updated_at=updated_at,
            plan_code=plan_code,
            template_code=template_code,
            allowed_at=allowed_at,
            allowed_by=allowed_by,
            allow_note=allow_note,
        )

        admin_trial_attempt.additional_properties = d
        return admin_trial_attempt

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
