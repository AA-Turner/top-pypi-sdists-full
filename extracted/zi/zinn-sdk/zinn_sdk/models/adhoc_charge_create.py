from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.adhoc_charge_create_recurrence import AdhocChargeCreateRecurrence
from ..models.adhoc_charge_create_subject_kind import AdhocChargeCreateSubjectKind
from ..models.adhoc_charge_create_tax_service_type import AdhocChargeCreateTaxServiceType
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdhocChargeCreate")


@_attrs_define
class AdhocChargeCreate:
    """
    Attributes:
        org_id (UUID):
        description (str):
        amount_minor (int): NET, integer minor units. Strictly positive: a zero line would assert on an invoice that the
            customer owes nothing for something, and a refund is a credit note rather than a negative charge.
        currency (str):
        recurrence (AdhocChargeCreateRecurrence):
        starts_on (datetime.date): Not earlier than yesterday — see the endpoint description.
        reason (str): Why this charge is being added. Stored on the row and in the audit log.
        ends_on (datetime.date | None | Unset):
        taxable (bool | Unset):  Default: True.
        tax_note (str | Unset): Required when `taxable` is false.
        internal_note (str | Unset):
        tax_service_type (AdhocChargeCreateTaxServiceType | Unset): The VAT classification. Blank = the platform's
            answer for an ad-hoc item (`general_service`). Use `electronically_supplied` for hosting: destination VAT with
            Zinn® as merchant of record, added on top of the NET amount. Default: AdhocChargeCreateTaxServiceType.VALUE_0.
        subject_kind (AdhocChargeCreateSubjectKind | Unset): `compute_service` = this charge IS the price of one of the
            customer's own Zinn® Cloud servers (`subject_id`, same organisation — refused otherwise). On the ordinary
            ladder's suspend rung that server is suspended for non-payment; payment restores it. Default:
            AdhocChargeCreateSubjectKind.VALUE_0.
        subject_id (None | Unset | UUID):
        invoice_lead_days (int | Unset): Issue each invoice this many days before its due date (not on a one-off). The
            early order is payable at once; the charge and the dunning ladder start on the due date. Default: 0.
    """

    org_id: UUID
    description: str
    amount_minor: int
    currency: str
    recurrence: AdhocChargeCreateRecurrence
    starts_on: datetime.date
    reason: str
    ends_on: datetime.date | None | Unset = UNSET
    taxable: bool | Unset = True
    tax_note: str | Unset = UNSET
    internal_note: str | Unset = UNSET
    tax_service_type: AdhocChargeCreateTaxServiceType | Unset = AdhocChargeCreateTaxServiceType.VALUE_0
    subject_kind: AdhocChargeCreateSubjectKind | Unset = AdhocChargeCreateSubjectKind.VALUE_0
    subject_id: None | Unset | UUID = UNSET
    invoice_lead_days: int | Unset = 0
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        description = self.description

        amount_minor = self.amount_minor

        currency = self.currency

        recurrence = self.recurrence.value

        starts_on = self.starts_on.isoformat()

        reason = self.reason

        ends_on: None | str | Unset
        if isinstance(self.ends_on, Unset):
            ends_on = UNSET
        elif isinstance(self.ends_on, datetime.date):
            ends_on = self.ends_on.isoformat()
        else:
            ends_on = self.ends_on

        taxable = self.taxable

        tax_note = self.tax_note

        internal_note = self.internal_note

        tax_service_type: str | Unset = UNSET
        if not isinstance(self.tax_service_type, Unset):
            tax_service_type = self.tax_service_type.value

        subject_kind: str | Unset = UNSET
        if not isinstance(self.subject_kind, Unset):
            subject_kind = self.subject_kind.value

        subject_id: None | str | Unset
        if isinstance(self.subject_id, Unset):
            subject_id = UNSET
        elif isinstance(self.subject_id, UUID):
            subject_id = str(self.subject_id)
        else:
            subject_id = self.subject_id

        invoice_lead_days = self.invoice_lead_days

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "description": description,
                "amount_minor": amount_minor,
                "currency": currency,
                "recurrence": recurrence,
                "starts_on": starts_on,
                "reason": reason,
            }
        )
        if ends_on is not UNSET:
            field_dict["ends_on"] = ends_on
        if taxable is not UNSET:
            field_dict["taxable"] = taxable
        if tax_note is not UNSET:
            field_dict["tax_note"] = tax_note
        if internal_note is not UNSET:
            field_dict["internal_note"] = internal_note
        if tax_service_type is not UNSET:
            field_dict["tax_service_type"] = tax_service_type
        if subject_kind is not UNSET:
            field_dict["subject_kind"] = subject_kind
        if subject_id is not UNSET:
            field_dict["subject_id"] = subject_id
        if invoice_lead_days is not UNSET:
            field_dict["invoice_lead_days"] = invoice_lead_days

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        description = d.pop("description")

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        recurrence = AdhocChargeCreateRecurrence(d.pop("recurrence"))

        starts_on = datetime.date.fromisoformat(d.pop("starts_on"))

        reason = d.pop("reason")

        def _parse_ends_on(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ends_on_type_0 = datetime.date.fromisoformat(data)

                return ends_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        ends_on = _parse_ends_on(d.pop("ends_on", UNSET))

        taxable = d.pop("taxable", UNSET)

        tax_note = d.pop("tax_note", UNSET)

        internal_note = d.pop("internal_note", UNSET)

        _tax_service_type = d.pop("tax_service_type", UNSET)
        tax_service_type: AdhocChargeCreateTaxServiceType | Unset
        if isinstance(_tax_service_type, Unset):
            tax_service_type = UNSET
        else:
            tax_service_type = AdhocChargeCreateTaxServiceType(_tax_service_type)

        _subject_kind = d.pop("subject_kind", UNSET)
        subject_kind: AdhocChargeCreateSubjectKind | Unset
        if isinstance(_subject_kind, Unset):
            subject_kind = UNSET
        else:
            subject_kind = AdhocChargeCreateSubjectKind(_subject_kind)

        def _parse_subject_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                subject_id_type_0 = UUID(data)

                return subject_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        subject_id = _parse_subject_id(d.pop("subject_id", UNSET))

        invoice_lead_days = d.pop("invoice_lead_days", UNSET)

        adhoc_charge_create = cls(
            org_id=org_id,
            description=description,
            amount_minor=amount_minor,
            currency=currency,
            recurrence=recurrence,
            starts_on=starts_on,
            reason=reason,
            ends_on=ends_on,
            taxable=taxable,
            tax_note=tax_note,
            internal_note=internal_note,
            tax_service_type=tax_service_type,
            subject_kind=subject_kind,
            subject_id=subject_id,
            invoice_lead_days=invoice_lead_days,
        )

        adhoc_charge_create.additional_properties = d
        return adhoc_charge_create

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
