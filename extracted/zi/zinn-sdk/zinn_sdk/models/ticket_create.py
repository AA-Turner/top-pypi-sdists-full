from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ticket_create_category import TicketCreateCategory
from ..models.ticket_kind_value import TicketKindValue
from ..models.ticket_priority import TicketPriority
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ticket_context_type_0 import TicketContextType0


T = TypeVar("T", bound="TicketCreate")


@_attrs_define
class TicketCreate:
    """Open a ticket. `channel` is deliberately absent — it is server-decided, so a caller cannot claim an API request
    arrived by another route.

        Attributes:
            subject (str):
            body (str): The customer's description — becomes the first message in the thread.
            priority (TicketPriority | Unset): How urgent the ticket is. The customer may propose one; staff decide.
            site_id (UUID | Unset): The site this is about. Must belong to the same org or the request is a 404.
            invoice_id (UUID | Unset): The invoice this is about. Must belong to the same org or the request is a 404.
            org_id (UUID | Unset): The organization to open it in. Required only when the caller holds `tickets.reply` in
                more than one org.
            on_behalf_of_org_id (UUID | Unset): The client org this is about — a reseller escalating to Zinn® on their
                client's behalf. Must be a **descendant** of the ticket's org or the request is a `404`; your client never sees
                this ticket, or us.
            deflection_id (UUID | Unset): The AI attempt (`POST /v1/tickets/deflect` with `ask_ai`) the customer saw before
                choosing "This didn't solve it — send to the team" (s1014 L39, TICKETAI) — counted as answered-then-ticketed. A
                new ticket needs one unless `category` is `abuse` or `legal`; see `createTicket`.
            category (TicketCreateCategory | Unset): What the request is about, as the form's category picker offers it
                (s1014 TICKETAI). `abuse` and `legal` (abuse reports, legal / GDPR requests) go straight to the team with no AI
                attempt; every other value needs one, unless `kind` is `suggestion`. `zinn_ads` is also a report sent from
                inside Zinn® Ads (docs/1006). Every product line sold has a value (P2-145: `server` a cloud server or VPS,
                `aged_domain`, `marketplace` an order, selling or a payout, `database`, `boards`, `campaigns`, `lms`,
                `reselling`), listed in the form's order with `other` last; the picked topic is handed to the support AI and the
                triage model with the message. Default: TicketCreateCategory.VALUE_0.
            kind (TicketKindValue | Unset): Whether the customer is reporting a problem or suggesting an improvement
                (docs/41, docs/1006). Every ticket that predates the field is a `problem`. `feature_request` (the dashboard's
                "Request a feature": an integration, a feature, an add-on or a bigger size of something we sell) and
                `bug_report` (the dashboard's "Report a bug") go to the team with no AI attempt and reach staff as a labelled
                notice (FEATREQ, owner 2026-11-29). Default: TicketKindValue.PROBLEM.
            context (None | TicketContextType0 | Unset): Where in the product the customer was when they opened the ticket,
                filled in by the dashboard (Zinn® Ads "Report a problem" / "Suggest an improvement", docs/1006). Free text from
                the customer's own session, shown to staff as-is; it grants nothing and is never resolved against another
                tenant's data. Null when the ticket was not opened from a product screen.
            grant_access (bool | Unset): "Give support access to this site" (s1014 L39): the customer's consent for staff to
                sign in to `site_id` while this ticket is open, for 7 days at most. Ignored without `site_id`. Listed on the
                ticket as `access`; withdraw with `revokeTicketAccess`. Default: False.
    """

    subject: str
    body: str
    priority: TicketPriority | Unset = UNSET
    site_id: UUID | Unset = UNSET
    invoice_id: UUID | Unset = UNSET
    org_id: UUID | Unset = UNSET
    on_behalf_of_org_id: UUID | Unset = UNSET
    deflection_id: UUID | Unset = UNSET
    category: TicketCreateCategory | Unset = TicketCreateCategory.VALUE_0
    kind: TicketKindValue | Unset = TicketKindValue.PROBLEM
    context: None | TicketContextType0 | Unset = UNSET
    grant_access: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ticket_context_type_0 import TicketContextType0  # noqa: PLC0415

        subject = self.subject

        body = self.body

        priority: str | Unset = UNSET
        if not isinstance(self.priority, Unset):
            priority = self.priority.value

        site_id: str | Unset = UNSET
        if not isinstance(self.site_id, Unset):
            site_id = str(self.site_id)

        invoice_id: str | Unset = UNSET
        if not isinstance(self.invoice_id, Unset):
            invoice_id = str(self.invoice_id)

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        on_behalf_of_org_id: str | Unset = UNSET
        if not isinstance(self.on_behalf_of_org_id, Unset):
            on_behalf_of_org_id = str(self.on_behalf_of_org_id)

        deflection_id: str | Unset = UNSET
        if not isinstance(self.deflection_id, Unset):
            deflection_id = str(self.deflection_id)

        category: str | Unset = UNSET
        if not isinstance(self.category, Unset):
            category = self.category.value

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

        grant_access = self.grant_access

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "subject": subject,
                "body": body,
            }
        )
        if priority is not UNSET:
            field_dict["priority"] = priority
        if site_id is not UNSET:
            field_dict["site_id"] = site_id
        if invoice_id is not UNSET:
            field_dict["invoice_id"] = invoice_id
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if on_behalf_of_org_id is not UNSET:
            field_dict["on_behalf_of_org_id"] = on_behalf_of_org_id
        if deflection_id is not UNSET:
            field_dict["deflection_id"] = deflection_id
        if category is not UNSET:
            field_dict["category"] = category
        if kind is not UNSET:
            field_dict["kind"] = kind
        if context is not UNSET:
            field_dict["context"] = context
        if grant_access is not UNSET:
            field_dict["grant_access"] = grant_access

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ticket_context_type_0 import TicketContextType0  # noqa: PLC0415

        d = dict(src_dict)
        subject = d.pop("subject")

        body = d.pop("body")

        _priority = d.pop("priority", UNSET)
        priority: TicketPriority | Unset
        if isinstance(_priority, Unset):
            priority = UNSET
        else:
            priority = TicketPriority(_priority)

        _site_id = d.pop("site_id", UNSET)
        site_id: UUID | Unset
        if isinstance(_site_id, Unset):
            site_id = UNSET
        else:
            site_id = UUID(_site_id)

        _invoice_id = d.pop("invoice_id", UNSET)
        invoice_id: UUID | Unset
        if isinstance(_invoice_id, Unset):
            invoice_id = UNSET
        else:
            invoice_id = UUID(_invoice_id)

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        _on_behalf_of_org_id = d.pop("on_behalf_of_org_id", UNSET)
        on_behalf_of_org_id: UUID | Unset
        if isinstance(_on_behalf_of_org_id, Unset):
            on_behalf_of_org_id = UNSET
        else:
            on_behalf_of_org_id = UUID(_on_behalf_of_org_id)

        _deflection_id = d.pop("deflection_id", UNSET)
        deflection_id: UUID | Unset
        if isinstance(_deflection_id, Unset):
            deflection_id = UNSET
        else:
            deflection_id = UUID(_deflection_id)

        _category = d.pop("category", UNSET)
        category: TicketCreateCategory | Unset
        if isinstance(_category, Unset):
            category = UNSET
        else:
            category = TicketCreateCategory(_category)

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

        grant_access = d.pop("grant_access", UNSET)

        ticket_create = cls(
            subject=subject,
            body=body,
            priority=priority,
            site_id=site_id,
            invoice_id=invoice_id,
            org_id=org_id,
            on_behalf_of_org_id=on_behalf_of_org_id,
            deflection_id=deflection_id,
            category=category,
            kind=kind,
            context=context,
            grant_access=grant_access,
        )

        ticket_create.additional_properties = d
        return ticket_create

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
