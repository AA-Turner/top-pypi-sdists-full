from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.quote_request_kind import QuoteRequestKind
from ..models.quote_request_status import QuoteRequestStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.quote_attachment_summary import QuoteAttachmentSummary


T = TypeVar("T", bound="QuoteRequest")


@_attrs_define
class QuoteRequest:
    """One enquiry as staff see it. **Staff-only** — it carries `internal_notes`.

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        reference (str):
        status (QuoteRequestStatus):
        kind (QuoteRequestKind):
        name (str):
        email (str):
        project_type (str):
        description (str):
        created_at (datetime.datetime):
        spam (bool | Unset): Held as an unsolicited sales pitch (owner, 2026-10-11): kept here, nobody was e-mailed and
            no confirmation was sent. `POST .../not-spam` releases it.
        spam_reason (str | Unset): Why the filter held it (the sales-script moves it matched), or who released it.
        topic (str | Unset): A contact message's topic; empty on a quote.
        topic_label (str | Unset):
        company (str | Unset):
        phone (str | Unset):
        country (str | Unset):
        project_type_label (str | Unset):
        stack (str | Unset):
        budget_band (str | Unset):
        budget_band_label (str | Unset):
        timeline (str | Unset):
        timeline_label (str | Unset):
        website_url (str | Unset):
        locale (str | Unset):
        source_page (str | Unset):
        internal_notes (str | Unset): Staff-only, and appended to rather than replaced. ⛔ Never rendered to the
            requester on any surface.
        quoted_amount_minor (int | None | Unset): Integer minor units beside `quoted_currency` (§2.8). Never a float.
        quoted_currency (str | Unset):
        quoted_at (datetime.datetime | None | Unset):
        decided_at (datetime.datetime | None | Unset):
        converted_org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        converted_org_name (str | Unset):
        converted_order_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        invoice_number (None | str | Unset): ⛔⛔ THREE states, and a client must render all three. `null` **with** a
            `converted_order_id` means billed and the invoicing sweep has not issued the document yet — normal and
            temporary. `null` with **no** order means not converted. Collapsing them shows a billed job as unbilled.
        attachment_count (int | Unset):
        attachments (list[QuoteAttachmentSummary] | Unset): ⛔ The LIST, not only the count. A count alone is what made
            this feature look finished and be unusable: an operator saw "3 files" on a job they were pricing and could open
            none of them.
    """

    id: UUID
    reference: str
    status: QuoteRequestStatus
    kind: QuoteRequestKind
    name: str
    email: str
    project_type: str
    description: str
    created_at: datetime.datetime
    spam: bool | Unset = UNSET
    spam_reason: str | Unset = UNSET
    topic: str | Unset = UNSET
    topic_label: str | Unset = UNSET
    company: str | Unset = UNSET
    phone: str | Unset = UNSET
    country: str | Unset = UNSET
    project_type_label: str | Unset = UNSET
    stack: str | Unset = UNSET
    budget_band: str | Unset = UNSET
    budget_band_label: str | Unset = UNSET
    timeline: str | Unset = UNSET
    timeline_label: str | Unset = UNSET
    website_url: str | Unset = UNSET
    locale: str | Unset = UNSET
    source_page: str | Unset = UNSET
    internal_notes: str | Unset = UNSET
    quoted_amount_minor: int | None | Unset = UNSET
    quoted_currency: str | Unset = UNSET
    quoted_at: datetime.datetime | None | Unset = UNSET
    decided_at: datetime.datetime | None | Unset = UNSET
    converted_org_id: UUID | Unset = UNSET
    converted_org_name: str | Unset = UNSET
    converted_order_id: UUID | Unset = UNSET
    invoice_number: None | str | Unset = UNSET
    attachment_count: int | Unset = UNSET
    attachments: list[QuoteAttachmentSummary] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        reference = self.reference

        status = self.status.value

        kind = self.kind.value

        name = self.name

        email = self.email

        project_type = self.project_type

        description = self.description

        created_at = self.created_at.isoformat()

        spam = self.spam

        spam_reason = self.spam_reason

        topic = self.topic

        topic_label = self.topic_label

        company = self.company

        phone = self.phone

        country = self.country

        project_type_label = self.project_type_label

        stack = self.stack

        budget_band = self.budget_band

        budget_band_label = self.budget_band_label

        timeline = self.timeline

        timeline_label = self.timeline_label

        website_url = self.website_url

        locale = self.locale

        source_page = self.source_page

        internal_notes = self.internal_notes

        quoted_amount_minor: int | None | Unset
        if isinstance(self.quoted_amount_minor, Unset):
            quoted_amount_minor = UNSET
        else:
            quoted_amount_minor = self.quoted_amount_minor

        quoted_currency = self.quoted_currency

        quoted_at: None | str | Unset
        if isinstance(self.quoted_at, Unset):
            quoted_at = UNSET
        elif isinstance(self.quoted_at, datetime.datetime):
            quoted_at = self.quoted_at.isoformat()
        else:
            quoted_at = self.quoted_at

        decided_at: None | str | Unset
        if isinstance(self.decided_at, Unset):
            decided_at = UNSET
        elif isinstance(self.decided_at, datetime.datetime):
            decided_at = self.decided_at.isoformat()
        else:
            decided_at = self.decided_at

        converted_org_id: str | Unset = UNSET
        if not isinstance(self.converted_org_id, Unset):
            converted_org_id = str(self.converted_org_id)

        converted_org_name = self.converted_org_name

        converted_order_id: str | Unset = UNSET
        if not isinstance(self.converted_order_id, Unset):
            converted_order_id = str(self.converted_order_id)

        invoice_number: None | str | Unset
        if isinstance(self.invoice_number, Unset):
            invoice_number = UNSET
        else:
            invoice_number = self.invoice_number

        attachment_count = self.attachment_count

        attachments: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.attachments, Unset):
            attachments = []
            for attachments_item_data in self.attachments:
                attachments_item = attachments_item_data.to_dict()
                attachments.append(attachments_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "reference": reference,
                "status": status,
                "kind": kind,
                "name": name,
                "email": email,
                "project_type": project_type,
                "description": description,
                "created_at": created_at,
            }
        )
        if spam is not UNSET:
            field_dict["spam"] = spam
        if spam_reason is not UNSET:
            field_dict["spam_reason"] = spam_reason
        if topic is not UNSET:
            field_dict["topic"] = topic
        if topic_label is not UNSET:
            field_dict["topic_label"] = topic_label
        if company is not UNSET:
            field_dict["company"] = company
        if phone is not UNSET:
            field_dict["phone"] = phone
        if country is not UNSET:
            field_dict["country"] = country
        if project_type_label is not UNSET:
            field_dict["project_type_label"] = project_type_label
        if stack is not UNSET:
            field_dict["stack"] = stack
        if budget_band is not UNSET:
            field_dict["budget_band"] = budget_band
        if budget_band_label is not UNSET:
            field_dict["budget_band_label"] = budget_band_label
        if timeline is not UNSET:
            field_dict["timeline"] = timeline
        if timeline_label is not UNSET:
            field_dict["timeline_label"] = timeline_label
        if website_url is not UNSET:
            field_dict["website_url"] = website_url
        if locale is not UNSET:
            field_dict["locale"] = locale
        if source_page is not UNSET:
            field_dict["source_page"] = source_page
        if internal_notes is not UNSET:
            field_dict["internal_notes"] = internal_notes
        if quoted_amount_minor is not UNSET:
            field_dict["quoted_amount_minor"] = quoted_amount_minor
        if quoted_currency is not UNSET:
            field_dict["quoted_currency"] = quoted_currency
        if quoted_at is not UNSET:
            field_dict["quoted_at"] = quoted_at
        if decided_at is not UNSET:
            field_dict["decided_at"] = decided_at
        if converted_org_id is not UNSET:
            field_dict["converted_org_id"] = converted_org_id
        if converted_org_name is not UNSET:
            field_dict["converted_org_name"] = converted_org_name
        if converted_order_id is not UNSET:
            field_dict["converted_order_id"] = converted_order_id
        if invoice_number is not UNSET:
            field_dict["invoice_number"] = invoice_number
        if attachment_count is not UNSET:
            field_dict["attachment_count"] = attachment_count
        if attachments is not UNSET:
            field_dict["attachments"] = attachments

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.quote_attachment_summary import QuoteAttachmentSummary  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        reference = d.pop("reference")

        status = QuoteRequestStatus(d.pop("status"))

        kind = QuoteRequestKind(d.pop("kind"))

        name = d.pop("name")

        email = d.pop("email")

        project_type = d.pop("project_type")

        description = d.pop("description")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        spam = d.pop("spam", UNSET)

        spam_reason = d.pop("spam_reason", UNSET)

        topic = d.pop("topic", UNSET)

        topic_label = d.pop("topic_label", UNSET)

        company = d.pop("company", UNSET)

        phone = d.pop("phone", UNSET)

        country = d.pop("country", UNSET)

        project_type_label = d.pop("project_type_label", UNSET)

        stack = d.pop("stack", UNSET)

        budget_band = d.pop("budget_band", UNSET)

        budget_band_label = d.pop("budget_band_label", UNSET)

        timeline = d.pop("timeline", UNSET)

        timeline_label = d.pop("timeline_label", UNSET)

        website_url = d.pop("website_url", UNSET)

        locale = d.pop("locale", UNSET)

        source_page = d.pop("source_page", UNSET)

        internal_notes = d.pop("internal_notes", UNSET)

        def _parse_quoted_amount_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        quoted_amount_minor = _parse_quoted_amount_minor(d.pop("quoted_amount_minor", UNSET))

        quoted_currency = d.pop("quoted_currency", UNSET)

        def _parse_quoted_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                quoted_at_type_0 = datetime.datetime.fromisoformat(data)

                return quoted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        quoted_at = _parse_quoted_at(d.pop("quoted_at", UNSET))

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

        _converted_org_id = d.pop("converted_org_id", UNSET)
        converted_org_id: UUID | Unset
        if isinstance(_converted_org_id, Unset):
            converted_org_id = UNSET
        else:
            converted_org_id = UUID(_converted_org_id)

        converted_org_name = d.pop("converted_org_name", UNSET)

        _converted_order_id = d.pop("converted_order_id", UNSET)
        converted_order_id: UUID | Unset
        if isinstance(_converted_order_id, Unset):
            converted_order_id = UNSET
        else:
            converted_order_id = UUID(_converted_order_id)

        def _parse_invoice_number(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        invoice_number = _parse_invoice_number(d.pop("invoice_number", UNSET))

        attachment_count = d.pop("attachment_count", UNSET)

        _attachments = d.pop("attachments", UNSET)
        attachments: list[QuoteAttachmentSummary] | Unset = UNSET
        if _attachments is not UNSET:
            attachments = []
            for attachments_item_data in _attachments:
                attachments_item = QuoteAttachmentSummary.from_dict(attachments_item_data)

                attachments.append(attachments_item)

        quote_request = cls(
            id=id,
            reference=reference,
            status=status,
            kind=kind,
            name=name,
            email=email,
            project_type=project_type,
            description=description,
            created_at=created_at,
            spam=spam,
            spam_reason=spam_reason,
            topic=topic,
            topic_label=topic_label,
            company=company,
            phone=phone,
            country=country,
            project_type_label=project_type_label,
            stack=stack,
            budget_band=budget_band,
            budget_band_label=budget_band_label,
            timeline=timeline,
            timeline_label=timeline_label,
            website_url=website_url,
            locale=locale,
            source_page=source_page,
            internal_notes=internal_notes,
            quoted_amount_minor=quoted_amount_minor,
            quoted_currency=quoted_currency,
            quoted_at=quoted_at,
            decided_at=decided_at,
            converted_org_id=converted_org_id,
            converted_org_name=converted_org_name,
            converted_order_id=converted_order_id,
            invoice_number=invoice_number,
            attachment_count=attachment_count,
            attachments=attachments,
        )

        quote_request.additional_properties = d
        return quote_request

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
