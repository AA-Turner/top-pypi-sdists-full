from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.dev_request_estimate_source import DevRequestEstimateSource
from ..models.dev_request_kind import DevRequestKind
from ..models.dev_request_status import DevRequestStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.dev_request_ai_draft_type_0 import DevRequestAiDraftType0
    from ..models.dev_request_quote import DevRequestQuote
    from ..models.dev_request_work_logs_item import DevRequestWorkLogsItem


T = TypeVar("T", bound="DevRequest")


@_attrs_define
class DevRequest:
    """
    Attributes:
        id (UUID):
        reference (str):
        org_id (UUID):
        title (str):
        kind (DevRequestKind):
        status (DevRequestStatus):
        created_at (datetime.datetime):
        work_logs (list[DevRequestWorkLogsItem]):
        site_id (None | Unset | UUID):
        ticket_id (None | Unset | UUID):
        description (str | Unset):
        access_consent (bool | Unset):
        estimate_note (str | Unset):
        estimate_source (DevRequestEstimateSource | Unset):
        quote (DevRequestQuote | None | Unset):
        approved_at (datetime.datetime | None | Unset):
        logged_minutes (int | Unset):
        billed_covered_minutes (int | Unset):
        billed_extra_minutes (int | Unset):
        extra_amount_minor (int | Unset):
        currency (None | str | Unset):
        backup_at (datetime.datetime | None | Unset):
        ready_at (datetime.datetime | None | Unset):
        completed_at (datetime.datetime | None | Unset):
        site_suspended (bool | Unset): The site is suspended because this request's invoice is unpaid.
        ai_draft (DevRequestAiDraftType0 | None | Unset): Staff only.
        flagged_large (bool | Unset): Staff only. Over 2 hours.
        auto_sent (bool | Unset): Staff only.
        estimated_by (str | Unset): Staff only.
    """

    id: UUID
    reference: str
    org_id: UUID
    title: str
    kind: DevRequestKind
    status: DevRequestStatus
    created_at: datetime.datetime
    work_logs: list[DevRequestWorkLogsItem]
    site_id: None | Unset | UUID = UNSET
    ticket_id: None | Unset | UUID = UNSET
    description: str | Unset = UNSET
    access_consent: bool | Unset = UNSET
    estimate_note: str | Unset = UNSET
    estimate_source: DevRequestEstimateSource | Unset = UNSET
    quote: DevRequestQuote | None | Unset = UNSET
    approved_at: datetime.datetime | None | Unset = UNSET
    logged_minutes: int | Unset = UNSET
    billed_covered_minutes: int | Unset = UNSET
    billed_extra_minutes: int | Unset = UNSET
    extra_amount_minor: int | Unset = UNSET
    currency: None | str | Unset = UNSET
    backup_at: datetime.datetime | None | Unset = UNSET
    ready_at: datetime.datetime | None | Unset = UNSET
    completed_at: datetime.datetime | None | Unset = UNSET
    site_suspended: bool | Unset = UNSET
    ai_draft: DevRequestAiDraftType0 | None | Unset = UNSET
    flagged_large: bool | Unset = UNSET
    auto_sent: bool | Unset = UNSET
    estimated_by: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.dev_request_ai_draft_type_0 import DevRequestAiDraftType0  # noqa: PLC0415
        from ..models.dev_request_quote import DevRequestQuote  # noqa: PLC0415

        id = str(self.id)

        reference = self.reference

        org_id = str(self.org_id)

        title = self.title

        kind = self.kind.value

        status = self.status.value

        created_at = self.created_at.isoformat()

        work_logs = []
        for work_logs_item_data in self.work_logs:
            work_logs_item = work_logs_item_data.to_dict()
            work_logs.append(work_logs_item)

        site_id: None | str | Unset
        if isinstance(self.site_id, Unset):
            site_id = UNSET
        elif isinstance(self.site_id, UUID):
            site_id = str(self.site_id)
        else:
            site_id = self.site_id

        ticket_id: None | str | Unset
        if isinstance(self.ticket_id, Unset):
            ticket_id = UNSET
        elif isinstance(self.ticket_id, UUID):
            ticket_id = str(self.ticket_id)
        else:
            ticket_id = self.ticket_id

        description = self.description

        access_consent = self.access_consent

        estimate_note = self.estimate_note

        estimate_source: str | Unset = UNSET
        if not isinstance(self.estimate_source, Unset):
            estimate_source = self.estimate_source.value

        quote: dict[str, Any] | None | Unset
        if isinstance(self.quote, Unset):
            quote = UNSET
        elif isinstance(self.quote, DevRequestQuote):
            quote = self.quote.to_dict()
        else:
            quote = self.quote

        approved_at: None | str | Unset
        if isinstance(self.approved_at, Unset):
            approved_at = UNSET
        elif isinstance(self.approved_at, datetime.datetime):
            approved_at = self.approved_at.isoformat()
        else:
            approved_at = self.approved_at

        logged_minutes = self.logged_minutes

        billed_covered_minutes = self.billed_covered_minutes

        billed_extra_minutes = self.billed_extra_minutes

        extra_amount_minor = self.extra_amount_minor

        currency: None | str | Unset
        if isinstance(self.currency, Unset):
            currency = UNSET
        else:
            currency = self.currency

        backup_at: None | str | Unset
        if isinstance(self.backup_at, Unset):
            backup_at = UNSET
        elif isinstance(self.backup_at, datetime.datetime):
            backup_at = self.backup_at.isoformat()
        else:
            backup_at = self.backup_at

        ready_at: None | str | Unset
        if isinstance(self.ready_at, Unset):
            ready_at = UNSET
        elif isinstance(self.ready_at, datetime.datetime):
            ready_at = self.ready_at.isoformat()
        else:
            ready_at = self.ready_at

        completed_at: None | str | Unset
        if isinstance(self.completed_at, Unset):
            completed_at = UNSET
        elif isinstance(self.completed_at, datetime.datetime):
            completed_at = self.completed_at.isoformat()
        else:
            completed_at = self.completed_at

        site_suspended = self.site_suspended

        ai_draft: dict[str, Any] | None | Unset
        if isinstance(self.ai_draft, Unset):
            ai_draft = UNSET
        elif isinstance(self.ai_draft, DevRequestAiDraftType0):
            ai_draft = self.ai_draft.to_dict()
        else:
            ai_draft = self.ai_draft

        flagged_large = self.flagged_large

        auto_sent = self.auto_sent

        estimated_by = self.estimated_by

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "reference": reference,
                "org_id": org_id,
                "title": title,
                "kind": kind,
                "status": status,
                "created_at": created_at,
                "work_logs": work_logs,
            }
        )
        if site_id is not UNSET:
            field_dict["site_id"] = site_id
        if ticket_id is not UNSET:
            field_dict["ticket_id"] = ticket_id
        if description is not UNSET:
            field_dict["description"] = description
        if access_consent is not UNSET:
            field_dict["access_consent"] = access_consent
        if estimate_note is not UNSET:
            field_dict["estimate_note"] = estimate_note
        if estimate_source is not UNSET:
            field_dict["estimate_source"] = estimate_source
        if quote is not UNSET:
            field_dict["quote"] = quote
        if approved_at is not UNSET:
            field_dict["approved_at"] = approved_at
        if logged_minutes is not UNSET:
            field_dict["logged_minutes"] = logged_minutes
        if billed_covered_minutes is not UNSET:
            field_dict["billed_covered_minutes"] = billed_covered_minutes
        if billed_extra_minutes is not UNSET:
            field_dict["billed_extra_minutes"] = billed_extra_minutes
        if extra_amount_minor is not UNSET:
            field_dict["extra_amount_minor"] = extra_amount_minor
        if currency is not UNSET:
            field_dict["currency"] = currency
        if backup_at is not UNSET:
            field_dict["backup_at"] = backup_at
        if ready_at is not UNSET:
            field_dict["ready_at"] = ready_at
        if completed_at is not UNSET:
            field_dict["completed_at"] = completed_at
        if site_suspended is not UNSET:
            field_dict["site_suspended"] = site_suspended
        if ai_draft is not UNSET:
            field_dict["ai_draft"] = ai_draft
        if flagged_large is not UNSET:
            field_dict["flagged_large"] = flagged_large
        if auto_sent is not UNSET:
            field_dict["auto_sent"] = auto_sent
        if estimated_by is not UNSET:
            field_dict["estimated_by"] = estimated_by

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.dev_request_ai_draft_type_0 import DevRequestAiDraftType0  # noqa: PLC0415
        from ..models.dev_request_quote import DevRequestQuote  # noqa: PLC0415
        from ..models.dev_request_work_logs_item import DevRequestWorkLogsItem  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        reference = d.pop("reference")

        org_id = UUID(d.pop("org_id"))

        title = d.pop("title")

        kind = DevRequestKind(d.pop("kind"))

        status = DevRequestStatus(d.pop("status"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        work_logs = []
        _work_logs = d.pop("work_logs")
        for work_logs_item_data in _work_logs:
            work_logs_item = DevRequestWorkLogsItem.from_dict(work_logs_item_data)

            work_logs.append(work_logs_item)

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

        def _parse_ticket_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ticket_id_type_0 = UUID(data)

                return ticket_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        ticket_id = _parse_ticket_id(d.pop("ticket_id", UNSET))

        description = d.pop("description", UNSET)

        access_consent = d.pop("access_consent", UNSET)

        estimate_note = d.pop("estimate_note", UNSET)

        _estimate_source = d.pop("estimate_source", UNSET)
        estimate_source: DevRequestEstimateSource | Unset
        if isinstance(_estimate_source, Unset):
            estimate_source = UNSET
        else:
            estimate_source = DevRequestEstimateSource(_estimate_source)

        def _parse_quote(data: object) -> DevRequestQuote | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                quote_type_1 = DevRequestQuote.from_dict(data)

                return quote_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(DevRequestQuote | None | Unset, data)

        quote = _parse_quote(d.pop("quote", UNSET))

        def _parse_approved_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                approved_at_type_0 = datetime.datetime.fromisoformat(data)

                return approved_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        approved_at = _parse_approved_at(d.pop("approved_at", UNSET))

        logged_minutes = d.pop("logged_minutes", UNSET)

        billed_covered_minutes = d.pop("billed_covered_minutes", UNSET)

        billed_extra_minutes = d.pop("billed_extra_minutes", UNSET)

        extra_amount_minor = d.pop("extra_amount_minor", UNSET)

        def _parse_currency(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        currency = _parse_currency(d.pop("currency", UNSET))

        def _parse_backup_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                backup_at_type_0 = datetime.datetime.fromisoformat(data)

                return backup_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        backup_at = _parse_backup_at(d.pop("backup_at", UNSET))

        def _parse_ready_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ready_at_type_0 = datetime.datetime.fromisoformat(data)

                return ready_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        ready_at = _parse_ready_at(d.pop("ready_at", UNSET))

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

        site_suspended = d.pop("site_suspended", UNSET)

        def _parse_ai_draft(data: object) -> DevRequestAiDraftType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                ai_draft_type_0 = DevRequestAiDraftType0.from_dict(data)

                return ai_draft_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(DevRequestAiDraftType0 | None | Unset, data)

        ai_draft = _parse_ai_draft(d.pop("ai_draft", UNSET))

        flagged_large = d.pop("flagged_large", UNSET)

        auto_sent = d.pop("auto_sent", UNSET)

        estimated_by = d.pop("estimated_by", UNSET)

        dev_request = cls(
            id=id,
            reference=reference,
            org_id=org_id,
            title=title,
            kind=kind,
            status=status,
            created_at=created_at,
            work_logs=work_logs,
            site_id=site_id,
            ticket_id=ticket_id,
            description=description,
            access_consent=access_consent,
            estimate_note=estimate_note,
            estimate_source=estimate_source,
            quote=quote,
            approved_at=approved_at,
            logged_minutes=logged_minutes,
            billed_covered_minutes=billed_covered_minutes,
            billed_extra_minutes=billed_extra_minutes,
            extra_amount_minor=extra_amount_minor,
            currency=currency,
            backup_at=backup_at,
            ready_at=ready_at,
            completed_at=completed_at,
            site_suspended=site_suspended,
            ai_draft=ai_draft,
            flagged_large=flagged_large,
            auto_sent=auto_sent,
            estimated_by=estimated_by,
        )

        dev_request.additional_properties = d
        return dev_request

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
