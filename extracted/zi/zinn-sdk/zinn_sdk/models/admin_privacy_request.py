from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.privacy_request_kind import PrivacyRequestKind
from ..models.privacy_request_status import PrivacyRequestStatus

if TYPE_CHECKING:
    from ..models.admin_privacy_request_result import AdminPrivacyRequestResult


T = TypeVar("T", bound="AdminPrivacyRequest")


@_attrs_define
class AdminPrivacyRequest:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        kind (PrivacyRequestKind):
        status (PrivacyRequestStatus):
        created_at (datetime.datetime):
        erase_after (datetime.datetime | None): Erasure only — when the cooling-off period ends and the erasure runs.
        completed_at (datetime.datetime | None):
        cancelled_at (datetime.datetime | None):
        expires_at (datetime.datetime | None): Export only — when the archive is deleted.
        size_bytes (int):
        row_count (int):
        table_count (int):
        retain_until (datetime.date | None): Erasure only — the last day the retained tax records are kept.
        org_name (str):
        requested_by (str): `user:<id>` — never an e-mail.
        cancelled_by (str):
        workflow_id (str):
        result (AdminPrivacyRequestResult): What the run did, in counts.
        error (str):
    """

    id: UUID
    org_id: UUID
    kind: PrivacyRequestKind
    status: PrivacyRequestStatus
    created_at: datetime.datetime
    erase_after: datetime.datetime | None
    completed_at: datetime.datetime | None
    cancelled_at: datetime.datetime | None
    expires_at: datetime.datetime | None
    size_bytes: int
    row_count: int
    table_count: int
    retain_until: datetime.date | None
    org_name: str
    requested_by: str
    cancelled_by: str
    workflow_id: str
    result: AdminPrivacyRequestResult
    error: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        kind = self.kind.value

        status = self.status.value

        created_at = self.created_at.isoformat()

        erase_after: None | str
        if isinstance(self.erase_after, datetime.datetime):
            erase_after = self.erase_after.isoformat()
        else:
            erase_after = self.erase_after

        completed_at: None | str
        if isinstance(self.completed_at, datetime.datetime):
            completed_at = self.completed_at.isoformat()
        else:
            completed_at = self.completed_at

        cancelled_at: None | str
        if isinstance(self.cancelled_at, datetime.datetime):
            cancelled_at = self.cancelled_at.isoformat()
        else:
            cancelled_at = self.cancelled_at

        expires_at: None | str
        if isinstance(self.expires_at, datetime.datetime):
            expires_at = self.expires_at.isoformat()
        else:
            expires_at = self.expires_at

        size_bytes = self.size_bytes

        row_count = self.row_count

        table_count = self.table_count

        retain_until: None | str
        if isinstance(self.retain_until, datetime.date):
            retain_until = self.retain_until.isoformat()
        else:
            retain_until = self.retain_until

        org_name = self.org_name

        requested_by = self.requested_by

        cancelled_by = self.cancelled_by

        workflow_id = self.workflow_id

        result = self.result.to_dict()

        error = self.error

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "kind": kind,
                "status": status,
                "created_at": created_at,
                "erase_after": erase_after,
                "completed_at": completed_at,
                "cancelled_at": cancelled_at,
                "expires_at": expires_at,
                "size_bytes": size_bytes,
                "row_count": row_count,
                "table_count": table_count,
                "retain_until": retain_until,
                "org_name": org_name,
                "requested_by": requested_by,
                "cancelled_by": cancelled_by,
                "workflow_id": workflow_id,
                "result": result,
                "error": error,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_privacy_request_result import AdminPrivacyRequestResult  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        kind = PrivacyRequestKind(d.pop("kind"))

        status = PrivacyRequestStatus(d.pop("status"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_erase_after(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                erase_after_type_0 = datetime.datetime.fromisoformat(data)

                return erase_after_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        erase_after = _parse_erase_after(d.pop("erase_after"))

        def _parse_completed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                completed_at_type_0 = datetime.datetime.fromisoformat(data)

                return completed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        completed_at = _parse_completed_at(d.pop("completed_at"))

        def _parse_cancelled_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                cancelled_at_type_0 = datetime.datetime.fromisoformat(data)

                return cancelled_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        cancelled_at = _parse_cancelled_at(d.pop("cancelled_at"))

        def _parse_expires_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                expires_at_type_0 = datetime.datetime.fromisoformat(data)

                return expires_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        expires_at = _parse_expires_at(d.pop("expires_at"))

        size_bytes = d.pop("size_bytes")

        row_count = d.pop("row_count")

        table_count = d.pop("table_count")

        def _parse_retain_until(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                retain_until_type_0 = datetime.date.fromisoformat(data)

                return retain_until_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        retain_until = _parse_retain_until(d.pop("retain_until"))

        org_name = d.pop("org_name")

        requested_by = d.pop("requested_by")

        cancelled_by = d.pop("cancelled_by")

        workflow_id = d.pop("workflow_id")

        result = AdminPrivacyRequestResult.from_dict(d.pop("result"))

        error = d.pop("error")

        admin_privacy_request = cls(
            id=id,
            org_id=org_id,
            kind=kind,
            status=status,
            created_at=created_at,
            erase_after=erase_after,
            completed_at=completed_at,
            cancelled_at=cancelled_at,
            expires_at=expires_at,
            size_bytes=size_bytes,
            row_count=row_count,
            table_count=table_count,
            retain_until=retain_until,
            org_name=org_name,
            requested_by=requested_by,
            cancelled_by=cancelled_by,
            workflow_id=workflow_id,
            result=result,
            error=error,
        )

        admin_privacy_request.additional_properties = d
        return admin_privacy_request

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
