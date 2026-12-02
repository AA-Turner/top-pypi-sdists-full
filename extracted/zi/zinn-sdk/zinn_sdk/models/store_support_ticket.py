from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.store_support_ticket_kind import StoreSupportTicketKind
from ..models.store_support_ticket_state import StoreSupportTicketState
from ..models.store_support_ticket_status import StoreSupportTicketStatus

if TYPE_CHECKING:
    from ..models.store_support_ticket_latest_reply_type_0 import StoreSupportTicketLatestReplyType0


T = TypeVar("T", bound="StoreSupportTicket")


@_attrs_define
class StoreSupportTicket:
    """
    Attributes:
        reference (str):  Example: ZT-7KQ3MX.
        kind (StoreSupportTicketKind):
        subject (str):
        status (StoreSupportTicketStatus):
        state (StoreSupportTicketState): What the plugin shows (it translates the label).
        created_at (datetime.datetime):
        last_message_at (datetime.datetime | None):
        latest_reply (None | StoreSupportTicketLatestReplyType0): Support's latest public reply, in the customer's
            language; null before one.
    """

    reference: str
    kind: StoreSupportTicketKind
    subject: str
    status: StoreSupportTicketStatus
    state: StoreSupportTicketState
    created_at: datetime.datetime
    last_message_at: datetime.datetime | None
    latest_reply: None | StoreSupportTicketLatestReplyType0
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.store_support_ticket_latest_reply_type_0 import StoreSupportTicketLatestReplyType0  # noqa: PLC0415

        reference = self.reference

        kind = self.kind.value

        subject = self.subject

        status = self.status.value

        state = self.state.value

        created_at = self.created_at.isoformat()

        last_message_at: None | str
        if isinstance(self.last_message_at, datetime.datetime):
            last_message_at = self.last_message_at.isoformat()
        else:
            last_message_at = self.last_message_at

        latest_reply: dict[str, Any] | None
        if isinstance(self.latest_reply, StoreSupportTicketLatestReplyType0):
            latest_reply = self.latest_reply.to_dict()
        else:
            latest_reply = self.latest_reply

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "reference": reference,
                "kind": kind,
                "subject": subject,
                "status": status,
                "state": state,
                "created_at": created_at,
                "last_message_at": last_message_at,
                "latest_reply": latest_reply,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.store_support_ticket_latest_reply_type_0 import StoreSupportTicketLatestReplyType0  # noqa: PLC0415

        d = dict(src_dict)
        reference = d.pop("reference")

        kind = StoreSupportTicketKind(d.pop("kind"))

        subject = d.pop("subject")

        status = StoreSupportTicketStatus(d.pop("status"))

        state = StoreSupportTicketState(d.pop("state"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_last_message_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_message_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_message_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_message_at = _parse_last_message_at(d.pop("last_message_at"))

        def _parse_latest_reply(data: object) -> None | StoreSupportTicketLatestReplyType0:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                latest_reply_type_0 = StoreSupportTicketLatestReplyType0.from_dict(data)

                return latest_reply_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | StoreSupportTicketLatestReplyType0, data)

        latest_reply = _parse_latest_reply(d.pop("latest_reply"))

        store_support_ticket = cls(
            reference=reference,
            kind=kind,
            subject=subject,
            status=status,
            state=state,
            created_at=created_at,
            last_message_at=last_message_at,
            latest_reply=latest_reply,
        )

        store_support_ticket.additional_properties = d
        return store_support_ticket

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
