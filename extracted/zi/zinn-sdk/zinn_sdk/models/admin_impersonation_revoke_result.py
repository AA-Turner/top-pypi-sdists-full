from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminImpersonationRevokeResult")


@_attrs_define
class AdminImpersonationRevokeResult:
    """
    Attributes:
        ended (bool):
        session_id (UUID):
        ended_at (datetime.datetime):
    """

    ended: bool
    session_id: UUID
    ended_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ended = self.ended

        session_id = str(self.session_id)

        ended_at = self.ended_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ended": ended,
                "session_id": session_id,
                "ended_at": ended_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ended = d.pop("ended")

        session_id = UUID(d.pop("session_id"))

        ended_at = datetime.datetime.fromisoformat(d.pop("ended_at"))

        admin_impersonation_revoke_result = cls(
            ended=ended,
            session_id=session_id,
            ended_at=ended_at,
        )

        admin_impersonation_revoke_result.additional_properties = d
        return admin_impersonation_revoke_result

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
