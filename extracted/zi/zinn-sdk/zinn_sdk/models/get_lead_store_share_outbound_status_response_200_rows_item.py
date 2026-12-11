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
        at (datetime.datetime):
        step (int | Unset): `zh_market` only, once sent: the last step sent (1-based).
        mailbox (str | Unset): `zh_market` only: the box that sent the last step.
        step_message_id (str | Unset): `zh_market` only: the Message-ID of the last step sent.
        reply_subject (str | Unset): Present once a reply is heard: the reply's subject.
        reply_text (str | Unset): Present once a reply is heard: its plain text (at most 20,000 characters), for the
            caller's staff thread.
        reply_message_id (str | Unset): Present once a reply is heard: the reply's own Message-ID.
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
    step: int | Unset = UNSET
    mailbox: str | Unset = UNSET
    step_message_id: str | Unset = UNSET
    reply_subject: str | Unset = UNSET
    reply_text: str | Unset = UNSET
    reply_message_id: str | Unset = UNSET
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

        step = self.step

        mailbox = self.mailbox

        step_message_id = self.step_message_id

        reply_subject = self.reply_subject

        reply_text = self.reply_text

        reply_message_id = self.reply_message_id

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
        if step is not UNSET:
            field_dict["step"] = step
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

        step = d.pop("step", UNSET)

        mailbox = d.pop("mailbox", UNSET)

        step_message_id = d.pop("step_message_id", UNSET)

        reply_subject = d.pop("reply_subject", UNSET)

        reply_text = d.pop("reply_text", UNSET)

        reply_message_id = d.pop("reply_message_id", UNSET)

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
            step=step,
            mailbox=mailbox,
            step_message_id=step_message_id,
            reply_subject=reply_subject,
            reply_text=reply_text,
            reply_message_id=reply_message_id,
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
