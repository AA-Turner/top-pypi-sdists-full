from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SuspendedMailbox")


@_attrs_define
class SuspendedMailbox:
    """
    Attributes:
        id (UUID):
        org_id (UUID):
        address (str):
        send_suspended_at (datetime.datetime | None):
        send_suspended_reason (str):
    """

    id: UUID
    org_id: UUID
    address: str
    send_suspended_at: datetime.datetime | None
    send_suspended_reason: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        address = self.address

        send_suspended_at: None | str
        if isinstance(self.send_suspended_at, datetime.datetime):
            send_suspended_at = self.send_suspended_at.isoformat()
        else:
            send_suspended_at = self.send_suspended_at

        send_suspended_reason = self.send_suspended_reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "address": address,
                "send_suspended_at": send_suspended_at,
                "send_suspended_reason": send_suspended_reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        address = d.pop("address")

        def _parse_send_suspended_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                send_suspended_at_type_0 = datetime.datetime.fromisoformat(data)

                return send_suspended_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        send_suspended_at = _parse_send_suspended_at(d.pop("send_suspended_at"))

        send_suspended_reason = d.pop("send_suspended_reason")

        suspended_mailbox = cls(
            id=id,
            org_id=org_id,
            address=address,
            send_suspended_at=send_suspended_at,
            send_suspended_reason=send_suspended_reason,
        )

        suspended_mailbox.additional_properties = d
        return suspended_mailbox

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
