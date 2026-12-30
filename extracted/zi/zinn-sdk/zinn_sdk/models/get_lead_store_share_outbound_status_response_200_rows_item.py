from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.get_lead_store_share_outbound_status_response_200_rows_item_state import (
    GetLeadStoreShareOutboundStatusResponse200RowsItemState,
)
from ..types import UNSET, Unset

T = TypeVar("T", bound="GetLeadStoreShareOutboundStatusResponse200RowsItem")


@_attrs_define
class GetLeadStoreShareOutboundStatusResponse200RowsItem:
    """
    Attributes:
        request_id (str):
        state (GetLeadStoreShareOutboundStatusResponse200RowsItemState):
        reason (str):
        not_before (datetime.datetime | None):
        message_id (str):
        at (datetime.datetime): When the row last CHANGED (a cancel or reply moves it); never the send time.
        sent_at (datetime.datetime | None | Unset): When the first step was sent; null before it.
        step (int | Unset): `zh_market` only, once sent: the last step sent (1-based).
        step_at (datetime.datetime | Unset): Once sent: when the last step (`step`) was sent. Absent on rows sent before
            2026-12-19.
        mailbox (str | Unset): `zh_market` only: the box that sent the last step.
        step_message_id (str | Unset): `zh_market` only: the Message-ID of the last step sent.
        reply_subject (str | Unset): Present once a reply is heard: the reply's subject.
        reply_text (str | Unset): Present once a reply is heard: its plain text (at most 20,000 characters), for the
            caller's staff thread.
        reply_message_id (str | Unset): Present once a reply is heard: the reply's own Message-ID.
        reply_sender (str | Unset): Present once a reply is heard (not on replies read before 2026-12-29): the bare
            address of its From line, lower case.
        reply_sender_proven (bool | None | Unset): Beside `reply_sender`: true when V2 proved that address as it read
            the mail (a DKIM signature or an SPF pass aligned with the From domain), false when it could check and neither
            proves it, null when it could not tell (for example a DNS fault).
        reply_empty (bool | Unset): Present once a reply is heard. True: the mail was read and no words of the person's
            own were found (an empty mail, or only quoted text), so `reply_text` is empty and no text will follow.
        unmatched (bool | Unset): True on a feed-only row (`request_id` `v2-reply-…`): a person's reply on one of the
            project's pooled boxes that answers none of its requests (e.g. a late answer to the project's old Instantly
            mail). Once per reply Message-ID; warm-up and automatic mail never appear.
        reply_from (str | Unset): Unmatched rows only: the replying address.
        reply_from_name (str | Unset): Unmatched rows only: the sender's display name.
        reply_mailbox (str | Unset): Unmatched rows only: the pooled box the reply reached.
        reply_at (datetime.datetime | Unset): Unmatched rows only: when the reply was sent (its own Date header, UTC;
            else when V2 read it).
    """

    request_id: str
    state: GetLeadStoreShareOutboundStatusResponse200RowsItemState
    reason: str
    not_before: datetime.datetime | None
    message_id: str
    at: datetime.datetime
    sent_at: datetime.datetime | None | Unset = UNSET
    step: int | Unset = UNSET
    step_at: datetime.datetime | Unset = UNSET
    mailbox: str | Unset = UNSET
    step_message_id: str | Unset = UNSET
    reply_subject: str | Unset = UNSET
    reply_text: str | Unset = UNSET
    reply_message_id: str | Unset = UNSET
    reply_sender: str | Unset = UNSET
    reply_sender_proven: bool | None | Unset = UNSET
    reply_empty: bool | Unset = UNSET
    unmatched: bool | Unset = UNSET
    reply_from: str | Unset = UNSET
    reply_from_name: str | Unset = UNSET
    reply_mailbox: str | Unset = UNSET
    reply_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        request_id = self.request_id

        state = self.state.value

        reason = self.reason

        not_before: None | str
        if isinstance(self.not_before, datetime.datetime):
            not_before = self.not_before.isoformat()
        else:
            not_before = self.not_before

        message_id = self.message_id

        at = self.at.isoformat()

        sent_at: None | str | Unset
        if isinstance(self.sent_at, Unset):
            sent_at = UNSET
        elif isinstance(self.sent_at, datetime.datetime):
            sent_at = self.sent_at.isoformat()
        else:
            sent_at = self.sent_at

        step = self.step

        step_at: str | Unset = UNSET
        if not isinstance(self.step_at, Unset):
            step_at = self.step_at.isoformat()

        mailbox = self.mailbox

        step_message_id = self.step_message_id

        reply_subject = self.reply_subject

        reply_text = self.reply_text

        reply_message_id = self.reply_message_id

        reply_sender = self.reply_sender

        reply_sender_proven: bool | None | Unset
        if isinstance(self.reply_sender_proven, Unset):
            reply_sender_proven = UNSET
        else:
            reply_sender_proven = self.reply_sender_proven

        reply_empty = self.reply_empty

        unmatched = self.unmatched

        reply_from = self.reply_from

        reply_from_name = self.reply_from_name

        reply_mailbox = self.reply_mailbox

        reply_at: str | Unset = UNSET
        if not isinstance(self.reply_at, Unset):
            reply_at = self.reply_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "request_id": request_id,
                "state": state,
                "reason": reason,
                "not_before": not_before,
                "message_id": message_id,
                "at": at,
            }
        )
        if sent_at is not UNSET:
            field_dict["sent_at"] = sent_at
        if step is not UNSET:
            field_dict["step"] = step
        if step_at is not UNSET:
            field_dict["step_at"] = step_at
        if mailbox is not UNSET:
            field_dict["mailbox"] = mailbox
        if step_message_id is not UNSET:
            field_dict["step_message_id"] = step_message_id
        if reply_subject is not UNSET:
            field_dict["reply_subject"] = reply_subject
        if reply_text is not UNSET:
            field_dict["reply_text"] = reply_text
        if reply_message_id is not UNSET:
            field_dict["reply_message_id"] = reply_message_id
        if reply_sender is not UNSET:
            field_dict["reply_sender"] = reply_sender
        if reply_sender_proven is not UNSET:
            field_dict["reply_sender_proven"] = reply_sender_proven
        if reply_empty is not UNSET:
            field_dict["reply_empty"] = reply_empty
        if unmatched is not UNSET:
            field_dict["unmatched"] = unmatched
        if reply_from is not UNSET:
            field_dict["reply_from"] = reply_from
        if reply_from_name is not UNSET:
            field_dict["reply_from_name"] = reply_from_name
        if reply_mailbox is not UNSET:
            field_dict["reply_mailbox"] = reply_mailbox
        if reply_at is not UNSET:
            field_dict["reply_at"] = reply_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        request_id = d.pop("request_id")

        state = GetLeadStoreShareOutboundStatusResponse200RowsItemState(d.pop("state"))

        reason = d.pop("reason")

        def _parse_not_before(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                not_before_type_0 = datetime.datetime.fromisoformat(data)

                return not_before_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        not_before = _parse_not_before(d.pop("not_before"))

        message_id = d.pop("message_id")

        at = datetime.datetime.fromisoformat(d.pop("at"))

        def _parse_sent_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                sent_at_type_0 = datetime.datetime.fromisoformat(data)

                return sent_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        sent_at = _parse_sent_at(d.pop("sent_at", UNSET))

        step = d.pop("step", UNSET)

        _step_at = d.pop("step_at", UNSET)
        step_at: datetime.datetime | Unset
        if isinstance(_step_at, Unset):
            step_at = UNSET
        else:
            step_at = datetime.datetime.fromisoformat(_step_at)

        mailbox = d.pop("mailbox", UNSET)

        step_message_id = d.pop("step_message_id", UNSET)

        reply_subject = d.pop("reply_subject", UNSET)

        reply_text = d.pop("reply_text", UNSET)

        reply_message_id = d.pop("reply_message_id", UNSET)

        reply_sender = d.pop("reply_sender", UNSET)

        def _parse_reply_sender_proven(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        reply_sender_proven = _parse_reply_sender_proven(d.pop("reply_sender_proven", UNSET))

        reply_empty = d.pop("reply_empty", UNSET)

        unmatched = d.pop("unmatched", UNSET)

        reply_from = d.pop("reply_from", UNSET)

        reply_from_name = d.pop("reply_from_name", UNSET)

        reply_mailbox = d.pop("reply_mailbox", UNSET)

        _reply_at = d.pop("reply_at", UNSET)
        reply_at: datetime.datetime | Unset
        if isinstance(_reply_at, Unset):
            reply_at = UNSET
        else:
            reply_at = datetime.datetime.fromisoformat(_reply_at)

        get_lead_store_share_outbound_status_response_200_rows_item = cls(
            request_id=request_id,
            state=state,
            reason=reason,
            not_before=not_before,
            message_id=message_id,
            at=at,
            sent_at=sent_at,
            step=step,
            step_at=step_at,
            mailbox=mailbox,
            step_message_id=step_message_id,
            reply_subject=reply_subject,
            reply_text=reply_text,
            reply_message_id=reply_message_id,
            reply_sender=reply_sender,
            reply_sender_proven=reply_sender_proven,
            reply_empty=reply_empty,
            unmatched=unmatched,
            reply_from=reply_from,
            reply_from_name=reply_from_name,
            reply_mailbox=reply_mailbox,
            reply_at=reply_at,
        )

        get_lead_store_share_outbound_status_response_200_rows_item.additional_properties = d
        return get_lead_store_share_outbound_status_response_200_rows_item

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
