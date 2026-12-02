from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.held_invoice_resolve_request_treatment import HeldInvoiceResolveRequestTreatment
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.held_invoice_resolve_request_ticket import HeldInvoiceResolveRequestTicket


T = TypeVar("T", bound="HeldInvoiceResolveRequest")


@_attrs_define
class HeldInvoiceResolveRequest:
    """
    Attributes:
        treatment (HeldInvoiceResolveRequestTreatment):
        reason (str | Unset): Required unless dry_run.
        country (str | Unset): The buyer's ISO country when the order has none.
        ticket_id (UUID | Unset):
        ticket (HeldInvoiceResolveRequestTicket | Unset):
        dry_run (bool | Unset): Return the figures only; record nothing.
    """

    treatment: HeldInvoiceResolveRequestTreatment
    reason: str | Unset = UNSET
    country: str | Unset = UNSET
    ticket_id: UUID | Unset = UNSET
    ticket: HeldInvoiceResolveRequestTicket | Unset = UNSET
    dry_run: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        treatment = self.treatment.value

        reason = self.reason

        country = self.country

        ticket_id: str | Unset = UNSET
        if not isinstance(self.ticket_id, Unset):
            ticket_id = str(self.ticket_id)

        ticket: dict[str, Any] | Unset = UNSET
        if not isinstance(self.ticket, Unset):
            ticket = self.ticket.to_dict()

        dry_run = self.dry_run

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "treatment": treatment,
            }
        )
        if reason is not UNSET:
            field_dict["reason"] = reason
        if country is not UNSET:
            field_dict["country"] = country
        if ticket_id is not UNSET:
            field_dict["ticket_id"] = ticket_id
        if ticket is not UNSET:
            field_dict["ticket"] = ticket
        if dry_run is not UNSET:
            field_dict["dry_run"] = dry_run

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.held_invoice_resolve_request_ticket import HeldInvoiceResolveRequestTicket  # noqa: PLC0415

        d = dict(src_dict)
        treatment = HeldInvoiceResolveRequestTreatment(d.pop("treatment"))

        reason = d.pop("reason", UNSET)

        country = d.pop("country", UNSET)

        _ticket_id = d.pop("ticket_id", UNSET)
        ticket_id: UUID | Unset
        if isinstance(_ticket_id, Unset):
            ticket_id = UNSET
        else:
            ticket_id = UUID(_ticket_id)

        _ticket = d.pop("ticket", UNSET)
        ticket: HeldInvoiceResolveRequestTicket | Unset
        if isinstance(_ticket, Unset):
            ticket = UNSET
        else:
            ticket = HeldInvoiceResolveRequestTicket.from_dict(_ticket)

        dry_run = d.pop("dry_run", UNSET)

        held_invoice_resolve_request = cls(
            treatment=treatment,
            reason=reason,
            country=country,
            ticket_id=ticket_id,
            ticket=ticket,
            dry_run=dry_run,
        )

        held_invoice_resolve_request.additional_properties = d
        return held_invoice_resolve_request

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
