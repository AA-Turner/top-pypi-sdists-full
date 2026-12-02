from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_ticket_priority import AdminTicketPriority
from ..models.admin_ticket_status import AdminTicketStatus
from ..models.admin_ticket_team_queue_type_1 import AdminTicketTeamQueueType1
from ..models.admin_ticket_team_queue_type_2_type_1 import AdminTicketTeamQueueType2Type1
from ..models.admin_ticket_team_queue_type_3_type_1 import AdminTicketTeamQueueType3Type1
from ..models.ticket_kind_value import TicketKindValue
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ticket_context_type_0 import TicketContextType0


T = TypeVar("T", bound="AdminTicket")


@_attrs_define
class AdminTicket:
    """A support ticket as staff see it (docs/41). The original six fields are unchanged and still the only required ones —
    everything the tickets subsystem added is optional, so the Customer 360 panel and the admin console's existing row
    type stay valid.

        Attributes:
            id (str):
            subject (str):
            status (AdminTicketStatus):
            priority (AdminTicketPriority):
            updated_at (datetime.datetime | None | Unset):
            channel (str | Unset):
            org_id (UUID | Unset):
            org_name (str | Unset): The owning organization's name — the staff queue shows whose ticket it is.
            site_id (None | Unset | UUID):
            invoice_id (None | Unset | UUID):
            on_behalf_of_org_id (None | Unset | UUID): The **client org** a reseller opened this ticket about. Null on every
                ordinary ticket.

                ⛔ Validated as a descendant of the ticket's own org and `404`d otherwise, so it can never name another tenant.
                It grants nothing — naming an org on a thread is not access to that org.
            requester_name (str | Unset): Who opened it. Empty when an org API key did (a key has no user).
            assignee_id (None | Unset | UUID):
            assignee_name (None | str | Unset):
            assigned_at (datetime.datetime | None | Unset):
            ai_hold (bool | Unset): Staff stopped the AI on this ticket (default false).
            first_response_at (datetime.datetime | None | Unset): When staff first replied publicly — the first-response SLA
                metric.
            resolved_at (datetime.datetime | None | Unset):
            closed_at (datetime.datetime | None | Unset):
            last_message_at (datetime.datetime | None | Unset):
            reopened_count (int | Unset):
            message_count (int | Unset): Messages in the thread including staff-internal notes.
            created_at (datetime.datetime | Unset):
            category (str | Unset): What the ticket is about, as the customer picked it on the form (`zinn_ads` for a report
                sent from inside Zinn® Ads, docs/1006 §report-an-issue). Empty when none was picked (an e-mail, a staff-opened
                ticket).
            kind (TicketKindValue | Unset): Whether the customer is reporting a problem or suggesting an improvement
                (docs/41, docs/1006). Every ticket that predates the field is a `problem`. `feature_request` (the dashboard's
                "Request a feature": an integration, a feature, an add-on or a bigger size of something we sell) and
                `bug_report` (the dashboard's "Report a bug") go to the team with no AI attempt and reach staff as a labelled
                notice (FEATREQ, owner 2026-11-29).
            context (None | TicketContextType0 | Unset): Where in the product the customer was when they opened the ticket,
                filled in by the dashboard (Zinn® Ads "Report a problem" / "Suggest an improvement", docs/1006). Free text from
                the customer's own session, shown to staff as-is; it grants nothing and is never resolved against another
                tenant's data. Null when the ticket was not opened from a product screen.
            product (None | str | Unset): The plugin product tag of a plugin-support ticket (ADR 0035); null otherwise.
            team_queue (AdminTicketTeamQueueType1 | AdminTicketTeamQueueType2Type1 | AdminTicketTeamQueueType3Type1 | None |
                Unset): `abuse` or `legal` when the ticket went straight to the team (no support AI, no automatic customer
                update); null for every other ticket (docs/41).
    """

    id: str
    subject: str
    status: AdminTicketStatus
    priority: AdminTicketPriority
    updated_at: datetime.datetime | None | Unset = UNSET
    channel: str | Unset = UNSET
    org_id: UUID | Unset = UNSET
    org_name: str | Unset = UNSET
    site_id: None | Unset | UUID = UNSET
    invoice_id: None | Unset | UUID = UNSET
    on_behalf_of_org_id: None | Unset | UUID = UNSET
    requester_name: str | Unset = UNSET
    assignee_id: None | Unset | UUID = UNSET
    assignee_name: None | str | Unset = UNSET
    assigned_at: datetime.datetime | None | Unset = UNSET
    ai_hold: bool | Unset = UNSET
    first_response_at: datetime.datetime | None | Unset = UNSET
    resolved_at: datetime.datetime | None | Unset = UNSET
    closed_at: datetime.datetime | None | Unset = UNSET
    last_message_at: datetime.datetime | None | Unset = UNSET
    reopened_count: int | Unset = UNSET
    message_count: int | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    category: str | Unset = UNSET
    kind: TicketKindValue | Unset = UNSET
    context: None | TicketContextType0 | Unset = UNSET
    product: None | str | Unset = UNSET
    team_queue: (
        AdminTicketTeamQueueType1 | AdminTicketTeamQueueType2Type1 | AdminTicketTeamQueueType3Type1 | None | Unset
    ) = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ticket_context_type_0 import TicketContextType0  # noqa: PLC0415

        id = self.id

        subject = self.subject

        status = self.status.value

        priority = self.priority.value

        updated_at: None | str | Unset
        if isinstance(self.updated_at, Unset):
            updated_at = UNSET
        elif isinstance(self.updated_at, datetime.datetime):
            updated_at = self.updated_at.isoformat()
        else:
            updated_at = self.updated_at

        channel = self.channel

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        org_name = self.org_name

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

        requester_name = self.requester_name

        assignee_id: None | str | Unset
        if isinstance(self.assignee_id, Unset):
            assignee_id = UNSET
        elif isinstance(self.assignee_id, UUID):
            assignee_id = str(self.assignee_id)
        else:
            assignee_id = self.assignee_id

        assignee_name: None | str | Unset
        if isinstance(self.assignee_name, Unset):
            assignee_name = UNSET
        else:
            assignee_name = self.assignee_name

        assigned_at: None | str | Unset
        if isinstance(self.assigned_at, Unset):
            assigned_at = UNSET
        elif isinstance(self.assigned_at, datetime.datetime):
            assigned_at = self.assigned_at.isoformat()
        else:
            assigned_at = self.assigned_at

        ai_hold = self.ai_hold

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

        reopened_count = self.reopened_count

        message_count = self.message_count

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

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

        product: None | str | Unset
        if isinstance(self.product, Unset):
            product = UNSET
        else:
            product = self.product

        team_queue: None | str | Unset
        if isinstance(self.team_queue, Unset):
            team_queue = UNSET
        elif isinstance(self.team_queue, AdminTicketTeamQueueType1):
            team_queue = self.team_queue.value
        elif isinstance(self.team_queue, AdminTicketTeamQueueType2Type1):
            team_queue = self.team_queue.value
        elif isinstance(self.team_queue, AdminTicketTeamQueueType3Type1):
            team_queue = self.team_queue.value
        else:
            team_queue = self.team_queue

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "subject": subject,
                "status": status,
                "priority": priority,
            }
        )
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at
        if channel is not UNSET:
            field_dict["channel"] = channel
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if org_name is not UNSET:
            field_dict["org_name"] = org_name
        if site_id is not UNSET:
            field_dict["site_id"] = site_id
        if invoice_id is not UNSET:
            field_dict["invoice_id"] = invoice_id
        if on_behalf_of_org_id is not UNSET:
            field_dict["on_behalf_of_org_id"] = on_behalf_of_org_id
        if requester_name is not UNSET:
            field_dict["requester_name"] = requester_name
        if assignee_id is not UNSET:
            field_dict["assignee_id"] = assignee_id
        if assignee_name is not UNSET:
            field_dict["assignee_name"] = assignee_name
        if assigned_at is not UNSET:
            field_dict["assigned_at"] = assigned_at
        if ai_hold is not UNSET:
            field_dict["ai_hold"] = ai_hold
        if first_response_at is not UNSET:
            field_dict["first_response_at"] = first_response_at
        if resolved_at is not UNSET:
            field_dict["resolved_at"] = resolved_at
        if closed_at is not UNSET:
            field_dict["closed_at"] = closed_at
        if last_message_at is not UNSET:
            field_dict["last_message_at"] = last_message_at
        if reopened_count is not UNSET:
            field_dict["reopened_count"] = reopened_count
        if message_count is not UNSET:
            field_dict["message_count"] = message_count
        if created_at is not UNSET:
            field_dict["created_at"] = created_at
        if category is not UNSET:
            field_dict["category"] = category
        if kind is not UNSET:
            field_dict["kind"] = kind
        if context is not UNSET:
            field_dict["context"] = context
        if product is not UNSET:
            field_dict["product"] = product
        if team_queue is not UNSET:
            field_dict["team_queue"] = team_queue

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ticket_context_type_0 import TicketContextType0  # noqa: PLC0415

        d = dict(src_dict)
        id = d.pop("id")

        subject = d.pop("subject")

        status = AdminTicketStatus(d.pop("status"))

        priority = AdminTicketPriority(d.pop("priority"))

        def _parse_updated_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                updated_at_type_0 = datetime.datetime.fromisoformat(data)

                return updated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        updated_at = _parse_updated_at(d.pop("updated_at", UNSET))

        channel = d.pop("channel", UNSET)

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        org_name = d.pop("org_name", UNSET)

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

        requester_name = d.pop("requester_name", UNSET)

        def _parse_assignee_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                assignee_id_type_0 = UUID(data)

                return assignee_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        assignee_id = _parse_assignee_id(d.pop("assignee_id", UNSET))

        def _parse_assignee_name(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        assignee_name = _parse_assignee_name(d.pop("assignee_name", UNSET))

        def _parse_assigned_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                assigned_at_type_0 = datetime.datetime.fromisoformat(data)

                return assigned_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        assigned_at = _parse_assigned_at(d.pop("assigned_at", UNSET))

        ai_hold = d.pop("ai_hold", UNSET)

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

        reopened_count = d.pop("reopened_count", UNSET)

        message_count = d.pop("message_count", UNSET)

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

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

        def _parse_product(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        product = _parse_product(d.pop("product", UNSET))

        def _parse_team_queue(
            data: object,
        ) -> AdminTicketTeamQueueType1 | AdminTicketTeamQueueType2Type1 | AdminTicketTeamQueueType3Type1 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                team_queue_type_1 = AdminTicketTeamQueueType1(data)

                return team_queue_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                team_queue_type_2_type_1 = AdminTicketTeamQueueType2Type1(data)

                return team_queue_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                team_queue_type_3_type_1 = AdminTicketTeamQueueType3Type1(data)

                return team_queue_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                AdminTicketTeamQueueType1
                | AdminTicketTeamQueueType2Type1
                | AdminTicketTeamQueueType3Type1
                | None
                | Unset,
                data,
            )

        team_queue = _parse_team_queue(d.pop("team_queue", UNSET))

        admin_ticket = cls(
            id=id,
            subject=subject,
            status=status,
            priority=priority,
            updated_at=updated_at,
            channel=channel,
            org_id=org_id,
            org_name=org_name,
            site_id=site_id,
            invoice_id=invoice_id,
            on_behalf_of_org_id=on_behalf_of_org_id,
            requester_name=requester_name,
            assignee_id=assignee_id,
            assignee_name=assignee_name,
            assigned_at=assigned_at,
            ai_hold=ai_hold,
            first_response_at=first_response_at,
            resolved_at=resolved_at,
            closed_at=closed_at,
            last_message_at=last_message_at,
            reopened_count=reopened_count,
            message_count=message_count,
            created_at=created_at,
            category=category,
            kind=kind,
            context=context,
            product=product,
            team_queue=team_queue,
        )

        admin_ticket.additional_properties = d
        return admin_ticket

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
