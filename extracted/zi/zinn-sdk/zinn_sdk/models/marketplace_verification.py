from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_verification_self_billing_vat_status import MarketplaceVerificationSelfBillingVatStatus
from ..models.marketplace_verification_state import MarketplaceVerificationState
from ..models.marketplace_verification_track import MarketplaceVerificationTrack
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.marketplace_verification_document import MarketplaceVerificationDocument
    from ..models.marketplace_verification_document_request import MarketplaceVerificationDocumentRequest
    from ..models.marketplace_verification_subject import MarketplaceVerificationSubject


T = TypeVar("T", bound="MarketplaceVerification")


@_attrs_define
class MarketplaceVerification:
    """
    Attributes:
        id (UUID):
        track (MarketplaceVerificationTrack): Which set of rules the identity file is judged against (docs/82 §7a). The
            company track is not the individual track with extra fields: the required documents, the number of natural
            persons and the approval rule all differ.
        state (MarketplaceVerificationState): Where the identity file is. `expired` is reached automatically when a
            recorded document expiry passes; the payout gate re-reads the dates rather than trusting this column, so it
            holds even if the sweep has not run.
        legal_name (str):
        country (str):
        self_billing_accepted (bool):
        subjects (list[MarketplaceVerificationSubject]):
        documents (list[MarketplaceVerificationDocument]): Live documents only — superseded uploads are kept but not
            listed here.
        document_requests (list[MarketplaceVerificationDocumentRequest]):
        company_number (str | Unset):
        registered_address (str | Unset):
        tin (str | Unset): Your Tax Identification Number as we hold it (`docs/331`). Returned so the screen can show
            what is on file and let you correct it — until Wave 37 this endpoint accepted a TIN and returned none, so the
            seller could not see whether theirs had saved.
        tin_issued_in (str | Unset): ISO-3166-1 alpha-2 jurisdiction that issued the TIN.
        tin_unavailable_reason (str | Unset): Set instead of `tin` where the jurisdiction legitimately issues or
            requires none. Empty when a TIN is held.
        residential_address (str | Unset): The individual seller's primary residence. Individual track only.
        residence_country (str | Unset): ISO-3166-1 alpha-2 country you live in; empty means the same as `country`.
        payout_bank_country (str | Unset): ISO-3166-1 alpha-2 country your payout bank is in.
        self_billing_vat_status (MarketplaceVerificationSelfBillingVatStatus | Unset): Your VAT position, as we hold it
            for the invoices we raise for you.
        self_billing_vat_number (str | Unset):
        submitted_at (datetime.datetime | None | Unset):
        reviewed_at (datetime.datetime | None | Unset):
        rejection_reason (str | Unset): Shown to the seller verbatim. A rejection with no reason is repeated.
    """

    id: UUID
    track: MarketplaceVerificationTrack
    state: MarketplaceVerificationState
    legal_name: str
    country: str
    self_billing_accepted: bool
    subjects: list[MarketplaceVerificationSubject]
    documents: list[MarketplaceVerificationDocument]
    document_requests: list[MarketplaceVerificationDocumentRequest]
    company_number: str | Unset = UNSET
    registered_address: str | Unset = UNSET
    tin: str | Unset = UNSET
    tin_issued_in: str | Unset = UNSET
    tin_unavailable_reason: str | Unset = UNSET
    residential_address: str | Unset = UNSET
    residence_country: str | Unset = UNSET
    payout_bank_country: str | Unset = UNSET
    self_billing_vat_status: MarketplaceVerificationSelfBillingVatStatus | Unset = UNSET
    self_billing_vat_number: str | Unset = UNSET
    submitted_at: datetime.datetime | None | Unset = UNSET
    reviewed_at: datetime.datetime | None | Unset = UNSET
    rejection_reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        track = self.track.value

        state = self.state.value

        legal_name = self.legal_name

        country = self.country

        self_billing_accepted = self.self_billing_accepted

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

        company_number = self.company_number

        registered_address = self.registered_address

        tin = self.tin

        tin_issued_in = self.tin_issued_in

        tin_unavailable_reason = self.tin_unavailable_reason

        residential_address = self.residential_address

        residence_country = self.residence_country

        payout_bank_country = self.payout_bank_country

        self_billing_vat_status: str | Unset = UNSET
        if not isinstance(self.self_billing_vat_status, Unset):
            self_billing_vat_status = self.self_billing_vat_status.value

        self_billing_vat_number = self.self_billing_vat_number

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

        rejection_reason = self.rejection_reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "track": track,
                "state": state,
                "legal_name": legal_name,
                "country": country,
                "self_billing_accepted": self_billing_accepted,
                "subjects": subjects,
                "documents": documents,
                "document_requests": document_requests,
            }
        )
        if company_number is not UNSET:
            field_dict["company_number"] = company_number
        if registered_address is not UNSET:
            field_dict["registered_address"] = registered_address
        if tin is not UNSET:
            field_dict["tin"] = tin
        if tin_issued_in is not UNSET:
            field_dict["tin_issued_in"] = tin_issued_in
        if tin_unavailable_reason is not UNSET:
            field_dict["tin_unavailable_reason"] = tin_unavailable_reason
        if residential_address is not UNSET:
            field_dict["residential_address"] = residential_address
        if residence_country is not UNSET:
            field_dict["residence_country"] = residence_country
        if payout_bank_country is not UNSET:
            field_dict["payout_bank_country"] = payout_bank_country
        if self_billing_vat_status is not UNSET:
            field_dict["self_billing_vat_status"] = self_billing_vat_status
        if self_billing_vat_number is not UNSET:
            field_dict["self_billing_vat_number"] = self_billing_vat_number
        if submitted_at is not UNSET:
            field_dict["submitted_at"] = submitted_at
        if reviewed_at is not UNSET:
            field_dict["reviewed_at"] = reviewed_at
        if rejection_reason is not UNSET:
            field_dict["rejection_reason"] = rejection_reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_verification_document import MarketplaceVerificationDocument  # noqa: PLC0415
        from ..models.marketplace_verification_document_request import MarketplaceVerificationDocumentRequest  # noqa: PLC0415
        from ..models.marketplace_verification_subject import MarketplaceVerificationSubject  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        track = MarketplaceVerificationTrack(d.pop("track"))

        state = MarketplaceVerificationState(d.pop("state"))

        legal_name = d.pop("legal_name")

        country = d.pop("country")

        self_billing_accepted = d.pop("self_billing_accepted")

        subjects = []
        _subjects = d.pop("subjects")
        for subjects_item_data in _subjects:
            subjects_item = MarketplaceVerificationSubject.from_dict(subjects_item_data)

            subjects.append(subjects_item)

        documents = []
        _documents = d.pop("documents")
        for documents_item_data in _documents:
            documents_item = MarketplaceVerificationDocument.from_dict(documents_item_data)

            documents.append(documents_item)

        document_requests = []
        _document_requests = d.pop("document_requests")
        for document_requests_item_data in _document_requests:
            document_requests_item = MarketplaceVerificationDocumentRequest.from_dict(document_requests_item_data)

            document_requests.append(document_requests_item)

        company_number = d.pop("company_number", UNSET)

        registered_address = d.pop("registered_address", UNSET)

        tin = d.pop("tin", UNSET)

        tin_issued_in = d.pop("tin_issued_in", UNSET)

        tin_unavailable_reason = d.pop("tin_unavailable_reason", UNSET)

        residential_address = d.pop("residential_address", UNSET)

        residence_country = d.pop("residence_country", UNSET)

        payout_bank_country = d.pop("payout_bank_country", UNSET)

        _self_billing_vat_status = d.pop("self_billing_vat_status", UNSET)
        self_billing_vat_status: MarketplaceVerificationSelfBillingVatStatus | Unset
        if isinstance(_self_billing_vat_status, Unset):
            self_billing_vat_status = UNSET
        else:
            self_billing_vat_status = MarketplaceVerificationSelfBillingVatStatus(_self_billing_vat_status)

        self_billing_vat_number = d.pop("self_billing_vat_number", UNSET)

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

        rejection_reason = d.pop("rejection_reason", UNSET)

        marketplace_verification = cls(
            id=id,
            track=track,
            state=state,
            legal_name=legal_name,
            country=country,
            self_billing_accepted=self_billing_accepted,
            subjects=subjects,
            documents=documents,
            document_requests=document_requests,
            company_number=company_number,
            registered_address=registered_address,
            tin=tin,
            tin_issued_in=tin_issued_in,
            tin_unavailable_reason=tin_unavailable_reason,
            residential_address=residential_address,
            residence_country=residence_country,
            payout_bank_country=payout_bank_country,
            self_billing_vat_status=self_billing_vat_status,
            self_billing_vat_number=self_billing_vat_number,
            submitted_at=submitted_at,
            reviewed_at=reviewed_at,
            rejection_reason=rejection_reason,
        )

        marketplace_verification.additional_properties = d
        return marketplace_verification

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
