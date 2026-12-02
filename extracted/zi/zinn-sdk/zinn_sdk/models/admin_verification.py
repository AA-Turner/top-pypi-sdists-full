from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_verification_state import MarketplaceVerificationState
from ..models.marketplace_verification_track import MarketplaceVerificationTrack
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_verification_document import AdminVerificationDocument
    from ..models.admin_verification_document_request_row import AdminVerificationDocumentRequestRow
    from ..models.admin_verification_sanctions import AdminVerificationSanctions
    from ..models.marketplace_payout_readiness import MarketplacePayoutReadiness
    from ..models.marketplace_verification_subject import MarketplaceVerificationSubject


T = TypeVar("T", bound="AdminVerification")


@_attrs_define
class AdminVerification:
    """One seller's identity file as staff see it — the evidence trail for why we paid someone.

    Attributes:
        id (UUID):
        vendor_id (UUID):
        org_id (UUID):
        display_name (str):
        track (MarketplaceVerificationTrack): Which set of rules the identity file is judged against (docs/82 §7a). The
            company track is not the individual track with extra fields: the required documents, the number of natural
            persons and the approval rule all differ.
        state (MarketplaceVerificationState): Where the identity file is. `expired` is reached automatically when a
            recorded document expiry passes; the payout gate re-reads the dates rather than trusting this column, so it
            holds even if the sweep has not run.
        legal_name (str):
        sanctions (AdminVerificationSanctions): The manual UK/EU/OFAC screen and its date (docs/82 §7a). ⛔ Staff-only —
            it appears on no seller-facing payload, because telling someone they are a possible match is tipping-off.
            `not_screened` is a hard payout block, not a neutral default: an unrecorded check cannot be shown to anyone
            later.
        missing (list[str]): What the file still needs, as machine-readable tokens.
        payout (MarketplacePayoutReadiness): Whether money may leave the platform to this seller today, and every reason
            it may not. docs/82 §7a — the same computation the payout runner performs.
        subjects (list[MarketplaceVerificationSubject]):
        documents (list[AdminVerificationDocument]): Every document, **including superseded ones** — the history an
            auditor asks for.
        document_requests (list[AdminVerificationDocumentRequestRow]):
        country (str | Unset):
        residence_country (str | Unset): ISO-3166-1 alpha-2; empty means `country`.
        payout_bank_country (str | Unset): ISO-3166-1 alpha-2.
        company_number (str | Unset):
        registered_address (str | Unset):
        self_billing_accepted_at (datetime.datetime | None | Unset):
        submitted_at (datetime.datetime | None | Unset):
        reviewed_at (datetime.datetime | None | Unset):
        reviewed_by (str | Unset):
        rejection_reason (str | Unset):
        relationship_ended_at (datetime.datetime | None | Unset):
        retention_delete_after (datetime.date | None | Unset): Ten years from the end of the relationship, not from
            upload — so an active seller's file is never deleted mid-relationship and a closed one ages out on a date a
            scheduled job can compute.
    """

    id: UUID
    vendor_id: UUID
    org_id: UUID
    display_name: str
    track: MarketplaceVerificationTrack
    state: MarketplaceVerificationState
    legal_name: str
    sanctions: AdminVerificationSanctions
    missing: list[str]
    payout: MarketplacePayoutReadiness
    subjects: list[MarketplaceVerificationSubject]
    documents: list[AdminVerificationDocument]
    document_requests: list[AdminVerificationDocumentRequestRow]
    country: str | Unset = UNSET
    residence_country: str | Unset = UNSET
    payout_bank_country: str | Unset = UNSET
    company_number: str | Unset = UNSET
    registered_address: str | Unset = UNSET
    self_billing_accepted_at: datetime.datetime | None | Unset = UNSET
    submitted_at: datetime.datetime | None | Unset = UNSET
    reviewed_at: datetime.datetime | None | Unset = UNSET
    reviewed_by: str | Unset = UNSET
    rejection_reason: str | Unset = UNSET
    relationship_ended_at: datetime.datetime | None | Unset = UNSET
    retention_delete_after: datetime.date | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        vendor_id = str(self.vendor_id)

        org_id = str(self.org_id)

        display_name = self.display_name

        track = self.track.value

        state = self.state.value

        legal_name = self.legal_name

        sanctions = self.sanctions.to_dict()

        missing = self.missing

        payout = self.payout.to_dict()

        subjects = []
        for subjects_item_data in self.subjects:
            subjects_item = subjects_item_data.to_dict()
            subjects.append(subjects_item)

        documents = []
        for documents_item_data in self.documents:
            documents_item = documents_item_data.to_dict()
            documents.append(documents_item)

        document_requests = []
        for document_requests_item_data in self.document_requests:
            document_requests_item = document_requests_item_data.to_dict()
            document_requests.append(document_requests_item)

        country = self.country

        residence_country = self.residence_country

        payout_bank_country = self.payout_bank_country

        company_number = self.company_number

        registered_address = self.registered_address

        self_billing_accepted_at: None | str | Unset
        if isinstance(self.self_billing_accepted_at, Unset):
            self_billing_accepted_at = UNSET
        elif isinstance(self.self_billing_accepted_at, datetime.datetime):
            self_billing_accepted_at = self.self_billing_accepted_at.isoformat()
        else:
            self_billing_accepted_at = self.self_billing_accepted_at

        submitted_at: None | str | Unset
        if isinstance(self.submitted_at, Unset):
            submitted_at = UNSET
        elif isinstance(self.submitted_at, datetime.datetime):
            submitted_at = self.submitted_at.isoformat()
        else:
            submitted_at = self.submitted_at

        reviewed_at: None | str | Unset
        if isinstance(self.reviewed_at, Unset):
            reviewed_at = UNSET
        elif isinstance(self.reviewed_at, datetime.datetime):
            reviewed_at = self.reviewed_at.isoformat()
        else:
            reviewed_at = self.reviewed_at

        reviewed_by = self.reviewed_by

        rejection_reason = self.rejection_reason

        relationship_ended_at: None | str | Unset
        if isinstance(self.relationship_ended_at, Unset):
            relationship_ended_at = UNSET
        elif isinstance(self.relationship_ended_at, datetime.datetime):
            relationship_ended_at = self.relationship_ended_at.isoformat()
        else:
            relationship_ended_at = self.relationship_ended_at

        retention_delete_after: None | str | Unset
        if isinstance(self.retention_delete_after, Unset):
            retention_delete_after = UNSET
        elif isinstance(self.retention_delete_after, datetime.date):
            retention_delete_after = self.retention_delete_after.isoformat()
        else:
            retention_delete_after = self.retention_delete_after

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "vendor_id": vendor_id,
                "org_id": org_id,
                "display_name": display_name,
                "track": track,
                "state": state,
                "legal_name": legal_name,
                "sanctions": sanctions,
                "missing": missing,
                "payout": payout,
                "subjects": subjects,
                "documents": documents,
                "document_requests": document_requests,
            }
        )
        if country is not UNSET:
            field_dict["country"] = country
        if residence_country is not UNSET:
            field_dict["residence_country"] = residence_country
        if payout_bank_country is not UNSET:
            field_dict["payout_bank_country"] = payout_bank_country
        if company_number is not UNSET:
            field_dict["company_number"] = company_number
        if registered_address is not UNSET:
            field_dict["registered_address"] = registered_address
        if self_billing_accepted_at is not UNSET:
            field_dict["self_billing_accepted_at"] = self_billing_accepted_at
        if submitted_at is not UNSET:
            field_dict["submitted_at"] = submitted_at
        if reviewed_at is not UNSET:
            field_dict["reviewed_at"] = reviewed_at
        if reviewed_by is not UNSET:
            field_dict["reviewed_by"] = reviewed_by
        if rejection_reason is not UNSET:
            field_dict["rejection_reason"] = rejection_reason
        if relationship_ended_at is not UNSET:
            field_dict["relationship_ended_at"] = relationship_ended_at
        if retention_delete_after is not UNSET:
            field_dict["retention_delete_after"] = retention_delete_after

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_verification_document import AdminVerificationDocument  # noqa: PLC0415
        from ..models.admin_verification_document_request_row import AdminVerificationDocumentRequestRow  # noqa: PLC0415
        from ..models.admin_verification_sanctions import AdminVerificationSanctions  # noqa: PLC0415
        from ..models.marketplace_payout_readiness import MarketplacePayoutReadiness  # noqa: PLC0415
        from ..models.marketplace_verification_subject import MarketplaceVerificationSubject  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        vendor_id = UUID(d.pop("vendor_id"))

        org_id = UUID(d.pop("org_id"))

        display_name = d.pop("display_name")

        track = MarketplaceVerificationTrack(d.pop("track"))

        state = MarketplaceVerificationState(d.pop("state"))

        legal_name = d.pop("legal_name")

        sanctions = AdminVerificationSanctions.from_dict(d.pop("sanctions"))

        missing = cast(list[str], d.pop("missing"))

        payout = MarketplacePayoutReadiness.from_dict(d.pop("payout"))

        subjects = []
        _subjects = d.pop("subjects")
        for subjects_item_data in _subjects:
            subjects_item = MarketplaceVerificationSubject.from_dict(subjects_item_data)

            subjects.append(subjects_item)

        documents = []
        _documents = d.pop("documents")
        for documents_item_data in _documents:
            documents_item = AdminVerificationDocument.from_dict(documents_item_data)

            documents.append(documents_item)

        document_requests = []
        _document_requests = d.pop("document_requests")
        for document_requests_item_data in _document_requests:
            document_requests_item = AdminVerificationDocumentRequestRow.from_dict(document_requests_item_data)

            document_requests.append(document_requests_item)

        country = d.pop("country", UNSET)

        residence_country = d.pop("residence_country", UNSET)

        payout_bank_country = d.pop("payout_bank_country", UNSET)

        company_number = d.pop("company_number", UNSET)

        registered_address = d.pop("registered_address", UNSET)

        def _parse_self_billing_accepted_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                self_billing_accepted_at_type_0 = datetime.datetime.fromisoformat(data)

                return self_billing_accepted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        self_billing_accepted_at = _parse_self_billing_accepted_at(d.pop("self_billing_accepted_at", UNSET))

        def _parse_submitted_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                submitted_at_type_0 = datetime.datetime.fromisoformat(data)

                return submitted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        submitted_at = _parse_submitted_at(d.pop("submitted_at", UNSET))

        def _parse_reviewed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reviewed_at_type_0 = datetime.datetime.fromisoformat(data)

                return reviewed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        reviewed_at = _parse_reviewed_at(d.pop("reviewed_at", UNSET))

        reviewed_by = d.pop("reviewed_by", UNSET)

        rejection_reason = d.pop("rejection_reason", UNSET)

        def _parse_relationship_ended_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                relationship_ended_at_type_0 = datetime.datetime.fromisoformat(data)

                return relationship_ended_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        relationship_ended_at = _parse_relationship_ended_at(d.pop("relationship_ended_at", UNSET))

        def _parse_retention_delete_after(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                retention_delete_after_type_0 = datetime.date.fromisoformat(data)

                return retention_delete_after_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        retention_delete_after = _parse_retention_delete_after(d.pop("retention_delete_after", UNSET))

        admin_verification = cls(
            id=id,
            vendor_id=vendor_id,
            org_id=org_id,
            display_name=display_name,
            track=track,
            state=state,
            legal_name=legal_name,
            sanctions=sanctions,
            missing=missing,
            payout=payout,
            subjects=subjects,
            documents=documents,
            document_requests=document_requests,
            country=country,
            residence_country=residence_country,
            payout_bank_country=payout_bank_country,
            company_number=company_number,
            registered_address=registered_address,
            self_billing_accepted_at=self_billing_accepted_at,
            submitted_at=submitted_at,
            reviewed_at=reviewed_at,
            reviewed_by=reviewed_by,
            rejection_reason=rejection_reason,
            relationship_ended_at=relationship_ended_at,
            retention_delete_after=retention_delete_after,
        )

        admin_verification.additional_properties = d
        return admin_verification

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
