from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_cold_reply_answer_status import EmailMarketingColdReplyAnswerStatus
from ..models.email_marketing_cold_reply_kind import EmailMarketingColdReplyKind
from ..models.email_marketing_cold_reply_label import EmailMarketingColdReplyLabel
from ..types import UNSET, Unset

T = TypeVar("T", bound="EmailMarketingColdReply")


@_attrs_define
class EmailMarketingColdReply:
    """
    Attributes:
        id (UUID):
        mailbox_id (None | UUID): The mailbox the reply reached; null on a live-chat reply (it reached no mailbox).
        kind (EmailMarketingColdReplyKind):
        from_email (str):
        received_at (datetime.datetime):
        read (bool):
        label (EmailMarketingColdReplyLabel):
        answer_status (EmailMarketingColdReplyAnswerStatus): The customer's answer to this reply from the Unibox: empty
            when none was written, `queued` while it is being sent, `sent`, or `failed` (it may be sent again).
        answer_detail (str): Why a `failed` answer failed: `mailbox` (the mailbox cannot send), `unavailable` (it could
            not be started; nothing was sent), `auth_<code>`, `smtp_<code>` or `network_<error>` from the mailbox's own mail
            server. Empty otherwise.
        answered_at (datetime.datetime | None):
        sequence_id (None | Unset | UUID):
        lead_id (None | Unset | UUID):
        from_name (str | Unset):
        subject (str | Unset):
        snippet (str | Unset): The reply's own words, without the quoted original.
        body (str | Unset): The reply's full text, without the quoted original (up to 20,000 characters). `snippet` is
            its first 500 characters; a reply stored before 2026-12-15 carries the snippet here.
    """

    id: UUID
    mailbox_id: None | UUID
    kind: EmailMarketingColdReplyKind
    from_email: str
    received_at: datetime.datetime
    read: bool
    label: EmailMarketingColdReplyLabel
    answer_status: EmailMarketingColdReplyAnswerStatus
    answer_detail: str
    answered_at: datetime.datetime | None
    sequence_id: None | Unset | UUID = UNSET
    lead_id: None | Unset | UUID = UNSET
    from_name: str | Unset = UNSET
    subject: str | Unset = UNSET
    snippet: str | Unset = UNSET
    body: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        mailbox_id: None | str
        if isinstance(self.mailbox_id, UUID):
            mailbox_id = str(self.mailbox_id)
        else:
            mailbox_id = self.mailbox_id

        kind = self.kind.value

        from_email = self.from_email

        received_at = self.received_at.isoformat()

        read = self.read

        label = self.label.value

        answer_status = self.answer_status.value

        answer_detail = self.answer_detail

        answered_at: None | str
        if isinstance(self.answered_at, datetime.datetime):
            answered_at = self.answered_at.isoformat()
        else:
            answered_at = self.answered_at

        sequence_id: None | str | Unset
        if isinstance(self.sequence_id, Unset):
            sequence_id = UNSET
        elif isinstance(self.sequence_id, UUID):
            sequence_id = str(self.sequence_id)
        else:
            sequence_id = self.sequence_id

        lead_id: None | str | Unset
        if isinstance(self.lead_id, Unset):
            lead_id = UNSET
        elif isinstance(self.lead_id, UUID):
            lead_id = str(self.lead_id)
        else:
            lead_id = self.lead_id

        from_name = self.from_name

        subject = self.subject

        snippet = self.snippet

        body = self.body

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "mailbox_id": mailbox_id,
                "kind": kind,
                "from_email": from_email,
                "received_at": received_at,
                "read": read,
                "label": label,
                "answer_status": answer_status,
                "answer_detail": answer_detail,
                "answered_at": answered_at,
            }
        )
        if sequence_id is not UNSET:
            field_dict["sequence_id"] = sequence_id
        if lead_id is not UNSET:
            field_dict["lead_id"] = lead_id
        if from_name is not UNSET:
            field_dict["from_name"] = from_name
        if subject is not UNSET:
            field_dict["subject"] = subject
        if snippet is not UNSET:
            field_dict["snippet"] = snippet
        if body is not UNSET:
            field_dict["body"] = body

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        def _parse_mailbox_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                mailbox_id_type_0 = UUID(data)

                return mailbox_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        mailbox_id = _parse_mailbox_id(d.pop("mailbox_id"))

        kind = EmailMarketingColdReplyKind(d.pop("kind"))

        from_email = d.pop("from_email")

        received_at = datetime.datetime.fromisoformat(d.pop("received_at"))

        read = d.pop("read")

        label = EmailMarketingColdReplyLabel(d.pop("label"))

        answer_status = EmailMarketingColdReplyAnswerStatus(d.pop("answer_status"))

        answer_detail = d.pop("answer_detail")

        def _parse_answered_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                answered_at_type_0 = datetime.datetime.fromisoformat(data)

                return answered_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        answered_at = _parse_answered_at(d.pop("answered_at"))

        def _parse_sequence_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                sequence_id_type_0 = UUID(data)

                return sequence_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        sequence_id = _parse_sequence_id(d.pop("sequence_id", UNSET))

        def _parse_lead_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                lead_id_type_0 = UUID(data)

                return lead_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        lead_id = _parse_lead_id(d.pop("lead_id", UNSET))

        from_name = d.pop("from_name", UNSET)

        subject = d.pop("subject", UNSET)

        snippet = d.pop("snippet", UNSET)

        body = d.pop("body", UNSET)

        email_marketing_cold_reply = cls(
            id=id,
            mailbox_id=mailbox_id,
            kind=kind,
            from_email=from_email,
            received_at=received_at,
            read=read,
            label=label,
            answer_status=answer_status,
            answer_detail=answer_detail,
            answered_at=answered_at,
            sequence_id=sequence_id,
            lead_id=lead_id,
            from_name=from_name,
            subject=subject,
            snippet=snippet,
            body=body,
        )

        email_marketing_cold_reply.additional_properties = d
        return email_marketing_cold_reply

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
