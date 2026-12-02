from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_compute_eligibility_state import AdminComputeEligibilityState

if TYPE_CHECKING:
    from ..models.admin_compute_eligibility_detail_envelope_data_readiness import (
        AdminComputeEligibilityDetailEnvelopeDataReadiness,
    )
    from ..models.admin_compute_eligibility_signals_item import AdminComputeEligibilitySignalsItem


T = TypeVar("T", bound="AdminComputeEligibilityDetailEnvelopeData")


@_attrs_define
class AdminComputeEligibilityDetailEnvelopeData:
    """
    Attributes:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        state (AdminComputeEligibilityState):
        legal_name (str):
        country (str):
        company_number (str):
        abuse_contact_email (str):
        intended_use (str):
        rejection_reason (str):
        submitted_at (datetime.datetime | None):
        reviewed_at (datetime.datetime | None):
        reviewed_by (str): Who decided. The evidence trail for why we let somebody run machines under our account name —
            an approval with no reviewer is one nobody can be asked about.
        id_check_required (bool): Whether a signal or a person ever asked this account for an ID check.
        id_check_outstanding (bool): Whether an ID check stands between the account and its next server now.
        signals (list[AdminComputeEligibilitySignalsItem]): Every fraud signal that fired, oldest first, with what was
            true when it did. Staff-only — the customer is never told which detector fired.
        flagged_at (datetime.datetime | None):
        flagged_by (str):
        has_document (bool):
        max_servers (int | None): A staff limit, or `null` for the account's default.
        max_vcpus (int | None):
        max_monthly_spend_minor (int | None):
        limits_note (str):
        limits_set_by (str):
        limits_set_at (datetime.datetime | None):
        readiness (AdminComputeEligibilityDetailEnvelopeDataReadiness):
    """

    org_id: UUID
    state: AdminComputeEligibilityState
    legal_name: str
    country: str
    company_number: str
    abuse_contact_email: str
    intended_use: str
    rejection_reason: str
    submitted_at: datetime.datetime | None
    reviewed_at: datetime.datetime | None
    reviewed_by: str
    id_check_required: bool
    id_check_outstanding: bool
    signals: list[AdminComputeEligibilitySignalsItem]
    flagged_at: datetime.datetime | None
    flagged_by: str
    has_document: bool
    max_servers: int | None
    max_vcpus: int | None
    max_monthly_spend_minor: int | None
    limits_note: str
    limits_set_by: str
    limits_set_at: datetime.datetime | None
    readiness: AdminComputeEligibilityDetailEnvelopeDataReadiness
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        state = self.state.value

        legal_name = self.legal_name

        country = self.country

        company_number = self.company_number

        abuse_contact_email = self.abuse_contact_email

        intended_use = self.intended_use

        rejection_reason = self.rejection_reason

        submitted_at: None | str
        if isinstance(self.submitted_at, datetime.datetime):
            submitted_at = self.submitted_at.isoformat()
        else:
            submitted_at = self.submitted_at

        reviewed_at: None | str
        if isinstance(self.reviewed_at, datetime.datetime):
            reviewed_at = self.reviewed_at.isoformat()
        else:
            reviewed_at = self.reviewed_at

        reviewed_by = self.reviewed_by

        id_check_required = self.id_check_required

        id_check_outstanding = self.id_check_outstanding

        signals = []
        for signals_item_data in self.signals:
            signals_item = signals_item_data.to_dict()
            signals.append(signals_item)

        flagged_at: None | str
        if isinstance(self.flagged_at, datetime.datetime):
            flagged_at = self.flagged_at.isoformat()
        else:
            flagged_at = self.flagged_at

        flagged_by = self.flagged_by

        has_document = self.has_document

        max_servers: int | None
        max_servers = self.max_servers

        max_vcpus: int | None
        max_vcpus = self.max_vcpus

        max_monthly_spend_minor: int | None
        max_monthly_spend_minor = self.max_monthly_spend_minor

        limits_note = self.limits_note

        limits_set_by = self.limits_set_by

        limits_set_at: None | str
        if isinstance(self.limits_set_at, datetime.datetime):
            limits_set_at = self.limits_set_at.isoformat()
        else:
            limits_set_at = self.limits_set_at

        readiness = self.readiness.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "state": state,
                "legal_name": legal_name,
                "country": country,
                "company_number": company_number,
                "abuse_contact_email": abuse_contact_email,
                "intended_use": intended_use,
                "rejection_reason": rejection_reason,
                "submitted_at": submitted_at,
                "reviewed_at": reviewed_at,
                "reviewed_by": reviewed_by,
                "id_check_required": id_check_required,
                "id_check_outstanding": id_check_outstanding,
                "signals": signals,
                "flagged_at": flagged_at,
                "flagged_by": flagged_by,
                "has_document": has_document,
                "max_servers": max_servers,
                "max_vcpus": max_vcpus,
                "max_monthly_spend_minor": max_monthly_spend_minor,
                "limits_note": limits_note,
                "limits_set_by": limits_set_by,
                "limits_set_at": limits_set_at,
                "readiness": readiness,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_compute_eligibility_detail_envelope_data_readiness import (
            AdminComputeEligibilityDetailEnvelopeDataReadiness,  # noqa: PLC0415
        )
        from ..models.admin_compute_eligibility_signals_item import AdminComputeEligibilitySignalsItem  # noqa: PLC0415

        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        state = AdminComputeEligibilityState(d.pop("state"))

        legal_name = d.pop("legal_name")

        country = d.pop("country")

        company_number = d.pop("company_number")

        abuse_contact_email = d.pop("abuse_contact_email")

        intended_use = d.pop("intended_use")

        rejection_reason = d.pop("rejection_reason")

        def _parse_submitted_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                submitted_at_type_0 = datetime.datetime.fromisoformat(data)

                return submitted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        submitted_at = _parse_submitted_at(d.pop("submitted_at"))

        def _parse_reviewed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reviewed_at_type_0 = datetime.datetime.fromisoformat(data)

                return reviewed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        reviewed_at = _parse_reviewed_at(d.pop("reviewed_at"))

        reviewed_by = d.pop("reviewed_by")

        id_check_required = d.pop("id_check_required")

        id_check_outstanding = d.pop("id_check_outstanding")

        signals = []
        _signals = d.pop("signals")
        for signals_item_data in _signals:
            signals_item = AdminComputeEligibilitySignalsItem.from_dict(signals_item_data)

            signals.append(signals_item)

        def _parse_flagged_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                flagged_at_type_0 = datetime.datetime.fromisoformat(data)

                return flagged_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        flagged_at = _parse_flagged_at(d.pop("flagged_at"))

        flagged_by = d.pop("flagged_by")

        has_document = d.pop("has_document")

        def _parse_max_servers(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        max_servers = _parse_max_servers(d.pop("max_servers"))

        def _parse_max_vcpus(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        max_vcpus = _parse_max_vcpus(d.pop("max_vcpus"))

        def _parse_max_monthly_spend_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        max_monthly_spend_minor = _parse_max_monthly_spend_minor(d.pop("max_monthly_spend_minor"))

        limits_note = d.pop("limits_note")

        limits_set_by = d.pop("limits_set_by")

        def _parse_limits_set_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                limits_set_at_type_0 = datetime.datetime.fromisoformat(data)

                return limits_set_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        limits_set_at = _parse_limits_set_at(d.pop("limits_set_at"))

        readiness = AdminComputeEligibilityDetailEnvelopeDataReadiness.from_dict(d.pop("readiness"))

        admin_compute_eligibility_detail_envelope_data = cls(
            org_id=org_id,
            state=state,
            legal_name=legal_name,
            country=country,
            company_number=company_number,
            abuse_contact_email=abuse_contact_email,
            intended_use=intended_use,
            rejection_reason=rejection_reason,
            submitted_at=submitted_at,
            reviewed_at=reviewed_at,
            reviewed_by=reviewed_by,
            id_check_required=id_check_required,
            id_check_outstanding=id_check_outstanding,
            signals=signals,
            flagged_at=flagged_at,
            flagged_by=flagged_by,
            has_document=has_document,
            max_servers=max_servers,
            max_vcpus=max_vcpus,
            max_monthly_spend_minor=max_monthly_spend_minor,
            limits_note=limits_note,
            limits_set_by=limits_set_by,
            limits_set_at=limits_set_at,
            readiness=readiness,
        )

        admin_compute_eligibility_detail_envelope_data.additional_properties = d
        return admin_compute_eligibility_detail_envelope_data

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
