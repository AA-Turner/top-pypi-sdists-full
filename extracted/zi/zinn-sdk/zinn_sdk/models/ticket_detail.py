from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ticket_kind_value import TicketKindValue
from ..models.ticket_priority import TicketPriority
from ..models.ticket_rating_type_1 import TicketRatingType1
from ..models.ticket_rating_type_2_type_1 import TicketRatingType2Type1
from ..models.ticket_rating_type_3_type_1 import TicketRatingType3Type1
from ..models.ticket_status import TicketStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ticket_access_grant import TicketAccessGrant
    from ..models.ticket_context_type_0 import TicketContextType0
    from ..models.ticket_merge import TicketMerge
    from ..models.ticket_message import TicketMessage


T = TypeVar("T", bound="TicketDetail")


@_attrs_define
class TicketDetail:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        subject (str):
        status (TicketStatus): Where a ticket sits in its lifecycle. `open` = waiting on us; `pending` = waiting on the
            customer; `solved` = we believe it is resolved and a customer reply reopens it; `closed` = terminal until staff
            reopen it.
        priority (TicketPriority): How urgent the ticket is. The customer may propose one; staff decide.
        channel (str): How the ticket reached us — `dashboard`, `api` or `staff`. Server-decided; an open string so a
            future channel is additive on both sides.
        assignee_name (None | str): The owning agent's display name (first name), or null while unassigned. The customer
            sees a **name** so they know a person owns their ticket; the agent's id and email are staff-only and never
            appear on this surface.
        reopened_count (int):
        message_count (int): Customer-visible messages in the thread — internal notes are not counted.
        created_at (datetime.datetime):
        updated_at (datetime.datetime):
        messages (list[TicketMessage]): The customer-visible thread in chronological order.
        access (list[TicketAccessGrant]): Site access the customer gave support on this ticket (s1014 L39).
        site_id (None | Unset | UUID):
        invoice_id (None | Unset | UUID):
        on_behalf_of_org_id (None | Unset | UUID): The **client org** a reseller opened this ticket about. Null on every
            ordinary ticket.

            ⛔ Validated as a descendant of the ticket's own org and `404`d otherwise, so it can never name another tenant.
            It grants nothing — naming an org on a thread is not access to that org.
        first_response_at (datetime.datetime | None | Unset):
        resolved_at (datetime.datetime | None | Unset):
        closed_at (datetime.datetime | None | Unset):
        last_message_at (datetime.datetime | None | Unset):
        category (str | Unset): What the ticket is about, as the customer picked it on the form (`zinn_ads` for a report
            sent from inside Zinn® Ads, §report-an-issue). Empty when none was picked (an e-mail, a staff-opened ticket).
        kind (TicketKindValue | Unset): Whether the customer is reporting a problem or suggesting an improvement. Every
            ticket that predates the field is a `problem`. `feature_request` (the dashboard's "Request a feature": an
            integration, a feature, an add-on or a bigger size of something we sell) and `bug_report` (the dashboard's
            "Report a bug") go to the team with no AI attempt and reach staff as a labelled notice (FEATREQ, owner
            2026-11-29).
        context (None | TicketContextType0 | Unset): Where in the product the customer was when they opened the ticket,
            filled in by the dashboard (Zinn® Ads "Report a problem" / "Suggest an improvement"). Free text from the
            customer's own session, shown to staff as-is; it grants nothing and is never resolved against another tenant's
            data. Null when the ticket was not opened from a product screen.
        rating (None | TicketRatingType1 | TicketRatingType2Type1 | TicketRatingType3Type1 | Unset): How the customer
            rated the way it ended.
        merged (TicketMerge | Unset): Present only on a `createTicket` (or assistant hand-off) answered with an EXISTING
            ticket by the spam guard (s1014 TICKETSPAM).
    """

    id: UUID
    org_id: UUID
    subject: str
    status: TicketStatus
    priority: TicketPriority
    channel: str
    assignee_name: None | str
    reopened_count: int
    message_count: int
    created_at: datetime.datetime
    updated_at: datetime.datetime
    messages: list[TicketMessage]
    access: list[TicketAccessGrant]
    site_id: None | Unset | UUID = UNSET
    invoice_id: None | Unset | UUID = UNSET
    on_behalf_of_org_id: None | Unset | UUID = UNSET
    first_response_at: datetime.datetime | None | Unset = UNSET
    resolved_at: datetime.datetime | None | Unset = UNSET
    closed_at: datetime.datetime | None | Unset = UNSET
    last_message_at: datetime.datetime | None | Unset = UNSET
    category: str | Unset = UNSET
    kind: TicketKindValue | Unset = UNSET
    context: None | TicketContextType0 | Unset = UNSET
    rating: None | TicketRatingType1 | TicketRatingType2Type1 | TicketRatingType3Type1 | Unset = UNSET
    merged: TicketMerge | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ticket_context_type_0 import TicketContextType0  # noqa: PLC0415

        id = str(self.id)

        org_id = str(self.org_id)

        subject = self.subject

        status = self.status.value

        priority = self.priority.value

        channel = self.channel

        assignee_name: None | str
        assignee_name = self.assignee_name

        reopened_count = self.reopened_count

        message_count = self.message_count

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        messages = []
        for messages_item_data in self.messages:
            messages_item = messages_item_data.to_dict()
            messages.append(messages_item)

        access = []
        for access_item_data in self.access:
            access_item = access_item_data.to_dict()
            access.append(access_item)

        site_id: None | str | Unset
        if isinstance(self.site_id, Unset):
            site_id = UNSET
        elif isinstance(self.site_id, UUID):
            site_id = str(self.site_id)
        else:
            site_id = self.site_id

        invoice_id: None | str | Unset
        if isinstance(self.invoice_id, Unset):
            invoice_id = UNSET
        elif isinstance(self.invoice_id, UUID):
            invoice_id = str(self.invoice_id)
        else:
            invoice_id = self.invoice_id

        on_behalf_of_org_id: None | str | Unset
        if isinstance(self.on_behalf_of_org_id, Unset):
            on_behalf_of_org_id = UNSET
        elif isinstance(self.on_behalf_of_org_id, UUID):
            on_behalf_of_org_id = str(self.on_behalf_of_org_id)
        else:
            on_behalf_of_org_id = self.on_behalf_of_org_id

        first_response_at: None | str | Unset
        if isinstance(self.first_response_at, Unset):
            first_response_at = UNSET
        elif isinstance(self.first_response_at, datetime.datetime):
            first_response_at = self.first_response_at.isoformat()
        else:
            first_response_at = self.first_response_at

        resolved_at: None | str | Unset
        if isinstance(self.resolved_at, Unset):
            resolved_at = UNSET
        elif isinstance(self.resolved_at, datetime.datetime):
            resolved_at = self.resolved_at.isoformat()
        else:
            resolved_at = self.resolved_at

        closed_at: None | str | Unset
        if isinstance(self.closed_at, Unset):
            closed_at = UNSET
        elif isinstance(self.closed_at, datetime.datetime):
            closed_at = self.closed_at.isoformat()
        else:
            closed_at = self.closed_at

        last_message_at: None | str | Unset
        if isinstance(self.last_message_at, Unset):
            last_message_at = UNSET
        elif isinstance(self.last_message_at, datetime.datetime):
            last_message_at = self.last_message_at.isoformat()
        else:
            last_message_at = self.last_message_at

        category = self.category

        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        context: dict[str, Any] | None | Unset
        if isinstance(self.context, Unset):
            context = UNSET
        elif isinstance(self.context, TicketContextType0):
            context = self.context.to_dict()
        else:
            context = self.context

        rating: None | str | Unset
        if isinstance(self.rating, Unset):
            rating = UNSET
        elif isinstance(self.rating, TicketRatingType1):
            rating = self.rating.value
        elif isinstance(self.rating, TicketRatingType2Type1):
            rating = self.rating.value
        elif isinstance(self.rating, TicketRatingType3Type1):
            rating = self.rating.value
        else:
            rating = self.rating

        merged: dict[str, Any] | Unset = UNSET
        if not isinstance(self.merged, Unset):
            merged = self.merged.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "subject": subject,
                "status": status,
                "priority": priority,
                "channel": channel,
                "assignee_name": assignee_name,
                "reopened_count": reopened_count,
                "message_count": message_count,
                "created_at": created_at,
                "updated_at": updated_at,
                "messages": messages,
                "access": access,
            }
        )
        if site_id is not UNSET:
            field_dict["site_id"] = site_id
        if invoice_id is not UNSET:
            field_dict["invoice_id"] = invoice_id
        if on_behalf_of_org_id is not UNSET:
            field_dict["on_behalf_of_org_id"] = on_behalf_of_org_id
        if first_response_at is not UNSET:
            field_dict["first_response_at"] = first_response_at
        if resolved_at is not UNSET:
            field_dict["resolved_at"] = resolved_at
        if closed_at is not UNSET:
            field_dict["closed_at"] = closed_at
        if last_message_at is not UNSET:
            field_dict["last_message_at"] = last_message_at
        if category is not UNSET:
            field_dict["category"] = category
        if kind is not UNSET:
            field_dict["kind"] = kind
        if context is not UNSET:
            field_dict["context"] = context
        if rating is not UNSET:
            field_dict["rating"] = rating
        if merged is not UNSET:
            field_dict["merged"] = merged

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ticket_access_grant import TicketAccessGrant  # noqa: PLC0415
        from ..models.ticket_context_type_0 import TicketContextType0  # noqa: PLC0415
        from ..models.ticket_merge import TicketMerge  # noqa: PLC0415
        from ..models.ticket_message import TicketMessage  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        subject = d.pop("subject")

        status = TicketStatus(d.pop("status"))

        priority = TicketPriority(d.pop("priority"))

        channel = d.pop("channel")

        def _parse_assignee_name(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        assignee_name = _parse_assignee_name(d.pop("assignee_name"))

        reopened_count = d.pop("reopened_count")

        message_count = d.pop("message_count")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        messages = []
        _messages = d.pop("messages")
        for messages_item_data in _messages:
            messages_item = TicketMessage.from_dict(messages_item_data)

            messages.append(messages_item)

        access = []
        _access = d.pop("access")
        for access_item_data in _access:
            access_item = TicketAccessGrant.from_dict(access_item_data)

            access.append(access_item)

        def _parse_site_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                site_id_type_0 = UUID(data)

                return site_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        site_id = _parse_site_id(d.pop("site_id", UNSET))

        def _parse_invoice_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                invoice_id_type_0 = UUID(data)

                return invoice_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        invoice_id = _parse_invoice_id(d.pop("invoice_id", UNSET))

        def _parse_on_behalf_of_org_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                on_behalf_of_org_id_type_0 = UUID(data)

                return on_behalf_of_org_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        on_behalf_of_org_id = _parse_on_behalf_of_org_id(d.pop("on_behalf_of_org_id", UNSET))

        def _parse_first_response_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                first_response_at_type_0 = datetime.datetime.fromisoformat(data)

                return first_response_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        first_response_at = _parse_first_response_at(d.pop("first_response_at", UNSET))

        def _parse_resolved_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                resolved_at_type_0 = datetime.datetime.fromisoformat(data)

                return resolved_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        resolved_at = _parse_resolved_at(d.pop("resolved_at", UNSET))

        def _parse_closed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                closed_at_type_0 = datetime.datetime.fromisoformat(data)

                return closed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        closed_at = _parse_closed_at(d.pop("closed_at", UNSET))

        def _parse_last_message_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_message_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_message_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_message_at = _parse_last_message_at(d.pop("last_message_at", UNSET))

        category = d.pop("category", UNSET)

        _kind = d.pop("kind", UNSET)
        kind: TicketKindValue | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = TicketKindValue(_kind)

        def _parse_context(data: object) -> None | TicketContextType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                componentsschemas_ticket_context_type_0 = TicketContextType0.from_dict(data)

                return componentsschemas_ticket_context_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | TicketContextType0 | Unset, data)

        context = _parse_context(d.pop("context", UNSET))

        def _parse_rating(
            data: object,
        ) -> None | TicketRatingType1 | TicketRatingType2Type1 | TicketRatingType3Type1 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                rating_type_1 = TicketRatingType1(data)

                return rating_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                rating_type_2_type_1 = TicketRatingType2Type1(data)

                return rating_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                rating_type_3_type_1 = TicketRatingType3Type1(data)

                return rating_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | TicketRatingType1 | TicketRatingType2Type1 | TicketRatingType3Type1 | Unset, data)

        rating = _parse_rating(d.pop("rating", UNSET))

        _merged = d.pop("merged", UNSET)
        merged: TicketMerge | Unset
        if isinstance(_merged, Unset):
            merged = UNSET
        else:
            merged = TicketMerge.from_dict(_merged)

        ticket_detail = cls(
            id=id,
            org_id=org_id,
            subject=subject,
            status=status,
            priority=priority,
            channel=channel,
            assignee_name=assignee_name,
            reopened_count=reopened_count,
            message_count=message_count,
            created_at=created_at,
            updated_at=updated_at,
            messages=messages,
            access=access,
            site_id=site_id,
            invoice_id=invoice_id,
            on_behalf_of_org_id=on_behalf_of_org_id,
            first_response_at=first_response_at,
            resolved_at=resolved_at,
            closed_at=closed_at,
            last_message_at=last_message_at,
            category=category,
            kind=kind,
            context=context,
            rating=rating,
            merged=merged,
        )

        ticket_detail.additional_properties = d
        return ticket_detail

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
