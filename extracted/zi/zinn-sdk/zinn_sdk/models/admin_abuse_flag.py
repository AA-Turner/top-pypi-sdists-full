from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_abuse_flag_severity import AdminAbuseFlagSeverity
from ..models.admin_abuse_flag_status import AdminAbuseFlagStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminAbuseFlag")


@_attrs_define
class AdminAbuseFlag:
    """An abuse/T&S flag. Empty until the abuse subsystem lands.

    Attributes:
        id (str):
        severity (AdminAbuseFlagSeverity):
        kind (str):
        status (AdminAbuseFlagStatus):
        opened_at (datetime.datetime | None | Unset):
        note (str | Unset):
    """

    id: str
    severity: AdminAbuseFlagSeverity
    kind: str
    status: AdminAbuseFlagStatus
    opened_at: datetime.datetime | None | Unset = UNSET
    note: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        severity = self.severity.value

        kind = self.kind

        status = self.status.value

        opened_at: None | str | Unset
        if isinstance(self.opened_at, Unset):
            opened_at = UNSET
        elif isinstance(self.opened_at, datetime.datetime):
            opened_at = self.opened_at.isoformat()
        else:
            opened_at = self.opened_at

        note = self.note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "severity": severity,
                "kind": kind,
                "status": status,
            }
        )
        if opened_at is not UNSET:
            field_dict["opened_at"] = opened_at
        if note is not UNSET:
            field_dict["note"] = note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        severity = AdminAbuseFlagSeverity(d.pop("severity"))

        kind = d.pop("kind")

        status = AdminAbuseFlagStatus(d.pop("status"))

        def _parse_opened_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                opened_at_type_0 = datetime.datetime.fromisoformat(data)

                return opened_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        opened_at = _parse_opened_at(d.pop("opened_at", UNSET))

        note = d.pop("note", UNSET)

        admin_abuse_flag = cls(
            id=id,
            severity=severity,
            kind=kind,
            status=status,
            opened_at=opened_at,
            note=note,
        )

        admin_abuse_flag.additional_properties = d
        return admin_abuse_flag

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
