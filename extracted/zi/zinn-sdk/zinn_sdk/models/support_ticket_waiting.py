from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.support_ticket_waiting_reason import SupportTicketWaitingReason
from ..types import UNSET, Unset

T = TypeVar("T", bound="SupportTicketWaiting")


@_attrs_define
class SupportTicketWaiting:
    """
    Attributes:
        ticket_id (UUID):
        org_id (UUID):
        subject (str):
        reason (SupportTicketWaitingReason):
        urgent (bool): The customer reports their site down / an outage — the shorter ladder.
        is_test (bool):
        level (int):
        waiting_since (datetime.datetime):
        customer_updates (int): How many 'a person has your ticket' updates the customer has been sent.
        detail (str | Unset):
        paged_at (datetime.datetime | None | Unset):
        escalated_at (datetime.datetime | None | Unset):
    """

    ticket_id: UUID
    org_id: UUID
    subject: str
    reason: SupportTicketWaitingReason
    urgent: bool
    is_test: bool
    level: int
    waiting_since: datetime.datetime
    customer_updates: int
    detail: str | Unset = UNSET
    paged_at: datetime.datetime | None | Unset = UNSET
    escalated_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ticket_id = str(self.ticket_id)

        org_id = str(self.org_id)

        subject = self.subject

        reason = self.reason.value

        urgent = self.urgent

        is_test = self.is_test

        level = self.level

        waiting_since = self.waiting_since.isoformat()

        customer_updates = self.customer_updates

        detail = self.detail

        paged_at: None | str | Unset
        if isinstance(self.paged_at, Unset):
            paged_at = UNSET
        elif isinstance(self.paged_at, datetime.datetime):
            paged_at = self.paged_at.isoformat()
        else:
            paged_at = self.paged_at

        escalated_at: None | str | Unset
        if isinstance(self.escalated_at, Unset):
            escalated_at = UNSET
        elif isinstance(self.escalated_at, datetime.datetime):
            escalated_at = self.escalated_at.isoformat()
        else:
            escalated_at = self.escalated_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ticket_id": ticket_id,
                "org_id": org_id,
                "subject": subject,
                "reason": reason,
                "urgent": urgent,
                "is_test": is_test,
                "level": level,
                "waiting_since": waiting_since,
                "customer_updates": customer_updates,
            }
        )
        if detail is not UNSET:
            field_dict["detail"] = detail
        if paged_at is not UNSET:
            field_dict["paged_at"] = paged_at
        if escalated_at is not UNSET:
            field_dict["escalated_at"] = escalated_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ticket_id = UUID(d.pop("ticket_id"))

        org_id = UUID(d.pop("org_id"))

        subject = d.pop("subject")

        reason = SupportTicketWaitingReason(d.pop("reason"))

        urgent = d.pop("urgent")

        is_test = d.pop("is_test")

        level = d.pop("level")

        waiting_since = datetime.datetime.fromisoformat(d.pop("waiting_since"))

        customer_updates = d.pop("customer_updates")

        detail = d.pop("detail", UNSET)

        def _parse_paged_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                paged_at_type_0 = datetime.datetime.fromisoformat(data)

                return paged_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        paged_at = _parse_paged_at(d.pop("paged_at", UNSET))

        def _parse_escalated_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                escalated_at_type_0 = datetime.datetime.fromisoformat(data)

                return escalated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        escalated_at = _parse_escalated_at(d.pop("escalated_at", UNSET))

        support_ticket_waiting = cls(
            ticket_id=ticket_id,
            org_id=org_id,
            subject=subject,
            reason=reason,
            urgent=urgent,
            is_test=is_test,
            level=level,
            waiting_since=waiting_since,
            customer_updates=customer_updates,
            detail=detail,
            paged_at=paged_at,
            escalated_at=escalated_at,
        )

        support_ticket_waiting.additional_properties = d
        return support_ticket_waiting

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
