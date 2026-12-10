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
