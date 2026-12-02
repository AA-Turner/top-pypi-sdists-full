from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ticket_author_kind import TicketAuthorKind

T = TypeVar("T", bound="ResellerSupportMessage")


@_attrs_define
class ResellerSupportMessage:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        author_kind (TicketAuthorKind): Who wrote a message — the customer, the support team or the platform.
        body (str):
        internal (bool): An internal note your client never sees.
        created_at (datetime.datetime):
    """

    id: UUID
    author_kind: TicketAuthorKind
    body: str
    internal: bool
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        author_kind = self.author_kind.value

        body = self.body

        internal = self.internal

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "author_kind": author_kind,
                "body": body,
                "internal": internal,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        author_kind = TicketAuthorKind(d.pop("author_kind"))

        body = d.pop("body")

        internal = d.pop("internal")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        reseller_support_message = cls(
            id=id,
            author_kind=author_kind,
            body=body,
            internal=internal,
            created_at=created_at,
        )

        reseller_support_message.additional_properties = d
        return reseller_support_message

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
