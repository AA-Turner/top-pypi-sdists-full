from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.abuse_category import AbuseCategory
from ..models.abuse_report_subject_kind import AbuseReportSubjectKind
from ..models.abuse_status import AbuseStatus
from ..models.site_status import SiteStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.abuse_report_detail_automation import AbuseReportDetailAutomation


T = TypeVar("T", bound="AbuseReportDetail")


@_attrs_define
class AbuseReportDetail:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        site (None | UUID):
        provider (str): Driver name of the reporting provider, or `manual`.
        category (AbuseCategory): What the provider says the site did. Deliberately coarse — a provider's own taxonomy
            is theirs and changes without notice, so adapters normalise into these and keep the vendor's raw label alongside
            in `reporter_category`.
        status (AbuseStatus): Where a report is in the operator loop. `expired` records that we did not act in time — a
            failure, kept rather than hidden.
        received_at (datetime.datetime):
        subject_kind (AbuseReportSubjectKind | Unset): Which of `site` and `compute_server` this report is about.
        site_domain (None | str | Unset):
        site_status (None | SiteStatus | Unset):
        compute_server (None | Unset | UUID): The server complained about, usually matched by its public address.
        server_label (None | str | Unset):
        server_suspended (bool | None | Unset): Whether that server is suspended now, for any reason.
        provider_ref (str | Unset): The provider's own id for the complaint. When present it is the dedupe key — the
            same complaint is re-delivered constantly.
        reporter_category (str | Unset): The provider's own words, kept because our enum is coarse.
        target_url (str | Unset): The specific URL or hostname complained about.
        respond_by (datetime.datetime | None | Unset): The provider's deadline. Null when they gave none — which is not
            the same as "no rush", so it sorts last rather than first.
        resolved_at (datetime.datetime | None | Unset):
        suspended_site (bool | Unset): Whether a staff member suspended the site because of THIS report.
        suspended_server (bool | Unset): Whether a staff member suspended the server because of THIS report.
        overdue (bool | Unset): Still open and past its deadline. A resolved report past its deadline is not overdue —
            it was answered.
        notes (str | Unset): Internal staff notes; never shown to a customer.
        case_ref (str | Unset): The provider's own case ids read out of the notice (`afcf32d299f58549 23907333`), space-
            separated. `provider_ref` stays the dedupe key.
        reporter_body (str | Unset): The complainant's raw text. May contain their name, email and postal address.
            Staff-only, and NEVER forwarded to the customer — the notify action sends a summary composed from structured
            fields instead.
        reply_to (str | Unset): The abuse desk's answer address the automated reply goes to.
        automation (AbuseReportDetailAutomation | Unset): What the intake automation did for this report and what it
            left for staff: our scan verdict, the action taken, and the case summary (`done`, `left`, `suspended_sites`,
            `banned_orgs`, `reply_id`). Empty until it ran.
    """

    id: UUID
    org_id: UUID
    site: None | UUID
    provider: str
    category: AbuseCategory
    status: AbuseStatus
    received_at: datetime.datetime
    subject_kind: AbuseReportSubjectKind | Unset = UNSET
    site_domain: None | str | Unset = UNSET
    site_status: None | SiteStatus | Unset = UNSET
    compute_server: None | Unset | UUID = UNSET
    server_label: None | str | Unset = UNSET
    server_suspended: bool | None | Unset = UNSET
    provider_ref: str | Unset = UNSET
    reporter_category: str | Unset = UNSET
    target_url: str | Unset = UNSET
    respond_by: datetime.datetime | None | Unset = UNSET
    resolved_at: datetime.datetime | None | Unset = UNSET
    suspended_site: bool | Unset = UNSET
    suspended_server: bool | Unset = UNSET
    overdue: bool | Unset = UNSET
    notes: str | Unset = UNSET
    case_ref: str | Unset = UNSET
    reporter_body: str | Unset = UNSET
    reply_to: str | Unset = UNSET
    automation: AbuseReportDetailAutomation | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        site: None | str
        if isinstance(self.site, UUID):
            site = str(self.site)
        else:
            site = self.site

        provider = self.provider

        category = self.category.value

        status = self.status.value

        received_at = self.received_at.isoformat()

        subject_kind: str | Unset = UNSET
        if not isinstance(self.subject_kind, Unset):
            subject_kind = self.subject_kind.value

        site_domain: None | str | Unset
        if isinstance(self.site_domain, Unset):
            site_domain = UNSET
        else:
            site_domain = self.site_domain

        site_status: None | str | Unset
        if isinstance(self.site_status, Unset):
            site_status = UNSET
        elif isinstance(self.site_status, SiteStatus):
            site_status = self.site_status.value
        else:
            site_status = self.site_status

        compute_server: None | str | Unset
        if isinstance(self.compute_server, Unset):
            compute_server = UNSET
        elif isinstance(self.compute_server, UUID):
            compute_server = str(self.compute_server)
        else:
            compute_server = self.compute_server

        server_label: None | str | Unset
        if isinstance(self.server_label, Unset):
            server_label = UNSET
        else:
            server_label = self.server_label

        server_suspended: bool | None | Unset
        if isinstance(self.server_suspended, Unset):
            server_suspended = UNSET
        else:
            server_suspended = self.server_suspended

        provider_ref = self.provider_ref

        reporter_category = self.reporter_category

        target_url = self.target_url

        respond_by: None | str | Unset
        if isinstance(self.respond_by, Unset):
            respond_by = UNSET
        elif isinstance(self.respond_by, datetime.datetime):
            respond_by = self.respond_by.isoformat()
        else:
            respond_by = self.respond_by

        resolved_at: None | str | Unset
        if isinstance(self.resolved_at, Unset):
            resolved_at = UNSET
        elif isinstance(self.resolved_at, datetime.datetime):
            resolved_at = self.resolved_at.isoformat()
        else:
            resolved_at = self.resolved_at

        suspended_site = self.suspended_site

        suspended_server = self.suspended_server

        overdue = self.overdue

        notes = self.notes

        case_ref = self.case_ref

        reporter_body = self.reporter_body

        reply_to = self.reply_to

        automation: dict[str, Any] | Unset = UNSET
        if not isinstance(self.automation, Unset):
            automation = self.automation.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "site": site,
                "provider": provider,
                "category": category,
                "status": status,
                "received_at": received_at,
            }
        )
        if subject_kind is not UNSET:
            field_dict["subject_kind"] = subject_kind
        if site_domain is not UNSET:
            field_dict["site_domain"] = site_domain
        if site_status is not UNSET:
            field_dict["site_status"] = site_status
        if compute_server is not UNSET:
            field_dict["compute_server"] = compute_server
        if server_label is not UNSET:
            field_dict["server_label"] = server_label
        if server_suspended is not UNSET:
            field_dict["server_suspended"] = server_suspended
        if provider_ref is not UNSET:
            field_dict["provider_ref"] = provider_ref
        if reporter_category is not UNSET:
            field_dict["reporter_category"] = reporter_category
        if target_url is not UNSET:
            field_dict["target_url"] = target_url
        if respond_by is not UNSET:
            field_dict["respond_by"] = respond_by
        if resolved_at is not UNSET:
            field_dict["resolved_at"] = resolved_at
        if suspended_site is not UNSET:
            field_dict["suspended_site"] = suspended_site
        if suspended_server is not UNSET:
            field_dict["suspended_server"] = suspended_server
        if overdue is not UNSET:
            field_dict["overdue"] = overdue
        if notes is not UNSET:
            field_dict["notes"] = notes
        if case_ref is not UNSET:
            field_dict["case_ref"] = case_ref
        if reporter_body is not UNSET:
            field_dict["reporter_body"] = reporter_body
        if reply_to is not UNSET:
            field_dict["reply_to"] = reply_to
        if automation is not UNSET:
            field_dict["automation"] = automation

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.abuse_report_detail_automation import AbuseReportDetailAutomation  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        def _parse_site(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                site_type_1 = UUID(data)

                return site_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        site = _parse_site(d.pop("site"))

        provider = d.pop("provider")

        category = AbuseCategory(d.pop("category"))

        status = AbuseStatus(d.pop("status"))

        received_at = datetime.datetime.fromisoformat(d.pop("received_at"))

        _subject_kind = d.pop("subject_kind", UNSET)
        subject_kind: AbuseReportSubjectKind | Unset
        if isinstance(_subject_kind, Unset):
            subject_kind = UNSET
        else:
            subject_kind = AbuseReportSubjectKind(_subject_kind)

        def _parse_site_domain(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        site_domain = _parse_site_domain(d.pop("site_domain", UNSET))

        def _parse_site_status(data: object) -> None | SiteStatus | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                site_status_type_1 = SiteStatus(data)

                return site_status_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteStatus | Unset, data)

        site_status = _parse_site_status(d.pop("site_status", UNSET))

        def _parse_compute_server(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                compute_server_type_1 = UUID(data)

                return compute_server_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        compute_server = _parse_compute_server(d.pop("compute_server", UNSET))

        def _parse_server_label(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        server_label = _parse_server_label(d.pop("server_label", UNSET))

        def _parse_server_suspended(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        server_suspended = _parse_server_suspended(d.pop("server_suspended", UNSET))

        provider_ref = d.pop("provider_ref", UNSET)

        reporter_category = d.pop("reporter_category", UNSET)

        target_url = d.pop("target_url", UNSET)

        def _parse_respond_by(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                respond_by_type_0 = datetime.datetime.fromisoformat(data)

                return respond_by_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        respond_by = _parse_respond_by(d.pop("respond_by", UNSET))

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

        suspended_site = d.pop("suspended_site", UNSET)

        suspended_server = d.pop("suspended_server", UNSET)

        overdue = d.pop("overdue", UNSET)

        notes = d.pop("notes", UNSET)

        case_ref = d.pop("case_ref", UNSET)

        reporter_body = d.pop("reporter_body", UNSET)

        reply_to = d.pop("reply_to", UNSET)

        _automation = d.pop("automation", UNSET)
        automation: AbuseReportDetailAutomation | Unset
        if isinstance(_automation, Unset):
            automation = UNSET
        else:
            automation = AbuseReportDetailAutomation.from_dict(_automation)

        abuse_report_detail = cls(
            id=id,
            org_id=org_id,
            site=site,
            provider=provider,
            category=category,
            status=status,
            received_at=received_at,
            subject_kind=subject_kind,
            site_domain=site_domain,
            site_status=site_status,
            compute_server=compute_server,
            server_label=server_label,
            server_suspended=server_suspended,
            provider_ref=provider_ref,
            reporter_category=reporter_category,
            target_url=target_url,
            respond_by=respond_by,
            resolved_at=resolved_at,
            suspended_site=suspended_site,
            suspended_server=suspended_server,
            overdue=overdue,
            notes=notes,
            case_ref=case_ref,
            reporter_body=reporter_body,
            reply_to=reply_to,
            automation=automation,
        )

        abuse_report_detail.additional_properties = d
        return abuse_report_detail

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
