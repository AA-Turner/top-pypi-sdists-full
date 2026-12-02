from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.proposal_status import ProposalStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.proposal_event import ProposalEvent
    from ..models.proposal_invoice import ProposalInvoice
    from ..models.proposal_line import ProposalLine
    from ..models.proposal_totals import ProposalTotals


T = TypeVar("T", bound="Proposal")


@_attrs_define
class Proposal:
    """
    Attributes:
        id (UUID):
        reference (str):
        status (ProposalStatus):
        title (str):
        currency (str):
        recipient_name (str):
        recipient_email (str):
        revision (int):
        created_at (datetime.datetime):
        lines (list[ProposalLine]):
        totals (ProposalTotals):
        events (list[ProposalEvent]):
        editable (bool):
        recipient_company (str | Unset):
        valid_until (datetime.date | None | Unset):
        sent_at (datetime.datetime | None | Unset):
        decided_at (datetime.datetime | None | Unset):
        paid_at (datetime.datetime | None | Unset):
        board_id (None | Unset | UUID):
        updated_at (datetime.datetime | Unset):
        message (str | Unset):
        terms (str | Unset):
        agency_tax_rate_id (None | Unset | UUID):
        recipient_country (str | Unset):
        recipient_tax_id (str | Unset):
        recipient_locale (str | Unset):
        accepted_revision (int | None | Unset):
        accepted_by_name (str | Unset):
        source_request_id (None | Unset | UUID):
        completed_at (datetime.datetime | None | Unset):
        invoice (None | ProposalInvoice | Unset):
        public_url (str | Unset): Returned ONCE, by `send`. Never readable again.
    """

    id: UUID
    reference: str
    status: ProposalStatus
    title: str
    currency: str
    recipient_name: str
    recipient_email: str
    revision: int
    created_at: datetime.datetime
    lines: list[ProposalLine]
    totals: ProposalTotals
    events: list[ProposalEvent]
    editable: bool
    recipient_company: str | Unset = UNSET
    valid_until: datetime.date | None | Unset = UNSET
    sent_at: datetime.datetime | None | Unset = UNSET
    decided_at: datetime.datetime | None | Unset = UNSET
    paid_at: datetime.datetime | None | Unset = UNSET
    board_id: None | Unset | UUID = UNSET
    updated_at: datetime.datetime | Unset = UNSET
    message: str | Unset = UNSET
    terms: str | Unset = UNSET
    agency_tax_rate_id: None | Unset | UUID = UNSET
    recipient_country: str | Unset = UNSET
    recipient_tax_id: str | Unset = UNSET
    recipient_locale: str | Unset = UNSET
    accepted_revision: int | None | Unset = UNSET
    accepted_by_name: str | Unset = UNSET
    source_request_id: None | Unset | UUID = UNSET
    completed_at: datetime.datetime | None | Unset = UNSET
    invoice: None | ProposalInvoice | Unset = UNSET
    public_url: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.proposal_invoice import ProposalInvoice  # noqa: PLC0415

        id = str(self.id)

        reference = self.reference

        status = self.status.value

        title = self.title

        currency = self.currency

        recipient_name = self.recipient_name

        recipient_email = self.recipient_email

        revision = self.revision

        created_at = self.created_at.isoformat()

        lines = []
        for lines_item_data in self.lines:
            lines_item = lines_item_data.to_dict()
            lines.append(lines_item)

        totals = self.totals.to_dict()

        events = []
        for events_item_data in self.events:
            events_item = events_item_data.to_dict()
            events.append(events_item)

        editable = self.editable

        recipient_company = self.recipient_company

        valid_until: None | str | Unset
        if isinstance(self.valid_until, Unset):
            valid_until = UNSET
        elif isinstance(self.valid_until, datetime.date):
            valid_until = self.valid_until.isoformat()
        else:
            valid_until = self.valid_until

        sent_at: None | str | Unset
        if isinstance(self.sent_at, Unset):
            sent_at = UNSET
        elif isinstance(self.sent_at, datetime.datetime):
            sent_at = self.sent_at.isoformat()
        else:
            sent_at = self.sent_at

        decided_at: None | str | Unset
        if isinstance(self.decided_at, Unset):
            decided_at = UNSET
        elif isinstance(self.decided_at, datetime.datetime):
            decided_at = self.decided_at.isoformat()
        else:
            decided_at = self.decided_at

        paid_at: None | str | Unset
        if isinstance(self.paid_at, Unset):
            paid_at = UNSET
        elif isinstance(self.paid_at, datetime.datetime):
            paid_at = self.paid_at.isoformat()
        else:
            paid_at = self.paid_at

        board_id: None | str | Unset
        if isinstance(self.board_id, Unset):
            board_id = UNSET
        elif isinstance(self.board_id, UUID):
            board_id = str(self.board_id)
        else:
            board_id = self.board_id

        updated_at: str | Unset = UNSET
        if not isinstance(self.updated_at, Unset):
            updated_at = self.updated_at.isoformat()

        message = self.message

        terms = self.terms

        agency_tax_rate_id: None | str | Unset
        if isinstance(self.agency_tax_rate_id, Unset):
            agency_tax_rate_id = UNSET
        elif isinstance(self.agency_tax_rate_id, UUID):
            agency_tax_rate_id = str(self.agency_tax_rate_id)
        else:
            agency_tax_rate_id = self.agency_tax_rate_id

        recipient_country = self.recipient_country

        recipient_tax_id = self.recipient_tax_id

        recipient_locale = self.recipient_locale

        accepted_revision: int | None | Unset
        if isinstance(self.accepted_revision, Unset):
            accepted_revision = UNSET
        else:
            accepted_revision = self.accepted_revision

        accepted_by_name = self.accepted_by_name

        source_request_id: None | str | Unset
        if isinstance(self.source_request_id, Unset):
            source_request_id = UNSET
        elif isinstance(self.source_request_id, UUID):
            source_request_id = str(self.source_request_id)
        else:
            source_request_id = self.source_request_id

        completed_at: None | str | Unset
        if isinstance(self.completed_at, Unset):
            completed_at = UNSET
        elif isinstance(self.completed_at, datetime.datetime):
            completed_at = self.completed_at.isoformat()
        else:
            completed_at = self.completed_at

        invoice: dict[str, Any] | None | Unset
        if isinstance(self.invoice, Unset):
            invoice = UNSET
        elif isinstance(self.invoice, ProposalInvoice):
            invoice = self.invoice.to_dict()
        else:
            invoice = self.invoice

        public_url = self.public_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "reference": reference,
                "status": status,
                "title": title,
                "currency": currency,
                "recipient_name": recipient_name,
                "recipient_email": recipient_email,
                "revision": revision,
                "created_at": created_at,
                "lines": lines,
                "totals": totals,
                "events": events,
                "editable": editable,
            }
        )
        if recipient_company is not UNSET:
            field_dict["recipient_company"] = recipient_company
        if valid_until is not UNSET:
            field_dict["valid_until"] = valid_until
        if sent_at is not UNSET:
            field_dict["sent_at"] = sent_at
        if decided_at is not UNSET:
            field_dict["decided_at"] = decided_at
        if paid_at is not UNSET:
            field_dict["paid_at"] = paid_at
        if board_id is not UNSET:
            field_dict["board_id"] = board_id
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at
        if message is not UNSET:
            field_dict["message"] = message
        if terms is not UNSET:
            field_dict["terms"] = terms
        if agency_tax_rate_id is not UNSET:
            field_dict["agency_tax_rate_id"] = agency_tax_rate_id
        if recipient_country is not UNSET:
            field_dict["recipient_country"] = recipient_country
        if recipient_tax_id is not UNSET:
            field_dict["recipient_tax_id"] = recipient_tax_id
        if recipient_locale is not UNSET:
            field_dict["recipient_locale"] = recipient_locale
        if accepted_revision is not UNSET:
            field_dict["accepted_revision"] = accepted_revision
        if accepted_by_name is not UNSET:
            field_dict["accepted_by_name"] = accepted_by_name
        if source_request_id is not UNSET:
            field_dict["source_request_id"] = source_request_id
        if completed_at is not UNSET:
            field_dict["completed_at"] = completed_at
        if invoice is not UNSET:
            field_dict["invoice"] = invoice
        if public_url is not UNSET:
            field_dict["public_url"] = public_url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.proposal_event import ProposalEvent  # noqa: PLC0415
        from ..models.proposal_invoice import ProposalInvoice  # noqa: PLC0415
        from ..models.proposal_line import ProposalLine  # noqa: PLC0415
        from ..models.proposal_totals import ProposalTotals  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        reference = d.pop("reference")

        status = ProposalStatus(d.pop("status"))

        title = d.pop("title")

        currency = d.pop("currency")

        recipient_name = d.pop("recipient_name")

        recipient_email = d.pop("recipient_email")

        revision = d.pop("revision")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        lines = []
        _lines = d.pop("lines")
        for lines_item_data in _lines:
            lines_item = ProposalLine.from_dict(lines_item_data)

            lines.append(lines_item)

        totals = ProposalTotals.from_dict(d.pop("totals"))

        events = []
        _events = d.pop("events")
        for events_item_data in _events:
            events_item = ProposalEvent.from_dict(events_item_data)

            events.append(events_item)

        editable = d.pop("editable")

        recipient_company = d.pop("recipient_company", UNSET)

        def _parse_valid_until(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                valid_until_type_0 = datetime.date.fromisoformat(data)

                return valid_until_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        valid_until = _parse_valid_until(d.pop("valid_until", UNSET))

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

        def _parse_decided_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                decided_at_type_0 = datetime.datetime.fromisoformat(data)

                return decided_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        decided_at = _parse_decided_at(d.pop("decided_at", UNSET))

        def _parse_paid_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                paid_at_type_0 = datetime.datetime.fromisoformat(data)

                return paid_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        paid_at = _parse_paid_at(d.pop("paid_at", UNSET))

        def _parse_board_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                board_id_type_0 = UUID(data)

                return board_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        board_id = _parse_board_id(d.pop("board_id", UNSET))

        _updated_at = d.pop("updated_at", UNSET)
        updated_at: datetime.datetime | Unset
        if isinstance(_updated_at, Unset):
            updated_at = UNSET
        else:
            updated_at = datetime.datetime.fromisoformat(_updated_at)

        message = d.pop("message", UNSET)

        terms = d.pop("terms", UNSET)

        def _parse_agency_tax_rate_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                agency_tax_rate_id_type_0 = UUID(data)

                return agency_tax_rate_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        agency_tax_rate_id = _parse_agency_tax_rate_id(d.pop("agency_tax_rate_id", UNSET))

        recipient_country = d.pop("recipient_country", UNSET)

        recipient_tax_id = d.pop("recipient_tax_id", UNSET)

        recipient_locale = d.pop("recipient_locale", UNSET)

        def _parse_accepted_revision(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        accepted_revision = _parse_accepted_revision(d.pop("accepted_revision", UNSET))

        accepted_by_name = d.pop("accepted_by_name", UNSET)

        def _parse_source_request_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                source_request_id_type_0 = UUID(data)

                return source_request_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        source_request_id = _parse_source_request_id(d.pop("source_request_id", UNSET))

        def _parse_completed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                completed_at_type_0 = datetime.datetime.fromisoformat(data)

                return completed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        completed_at = _parse_completed_at(d.pop("completed_at", UNSET))

        def _parse_invoice(data: object) -> None | ProposalInvoice | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                invoice_type_0 = ProposalInvoice.from_dict(data)

                return invoice_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | ProposalInvoice | Unset, data)

        invoice = _parse_invoice(d.pop("invoice", UNSET))

        public_url = d.pop("public_url", UNSET)

        proposal = cls(
            id=id,
            reference=reference,
            status=status,
            title=title,
            currency=currency,
            recipient_name=recipient_name,
            recipient_email=recipient_email,
            revision=revision,
            created_at=created_at,
            lines=lines,
            totals=totals,
            events=events,
            editable=editable,
            recipient_company=recipient_company,
            valid_until=valid_until,
            sent_at=sent_at,
            decided_at=decided_at,
            paid_at=paid_at,
            board_id=board_id,
            updated_at=updated_at,
            message=message,
            terms=terms,
            agency_tax_rate_id=agency_tax_rate_id,
            recipient_country=recipient_country,
            recipient_tax_id=recipient_tax_id,
            recipient_locale=recipient_locale,
            accepted_revision=accepted_revision,
            accepted_by_name=accepted_by_name,
            source_request_id=source_request_id,
            completed_at=completed_at,
            invoice=invoice,
            public_url=public_url,
        )

        proposal.additional_properties = d
        return proposal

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
