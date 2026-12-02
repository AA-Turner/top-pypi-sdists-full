from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.adhoc_charge_kind import AdhocChargeKind
from ..models.adhoc_charge_recurrence import AdhocChargeRecurrence
from ..models.adhoc_charge_status import AdhocChargeStatus
from ..models.adhoc_charge_tax_service_type import AdhocChargeTaxServiceType
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.adhoc_charge_renews_as_type_1 import AdhocChargeRenewsAsType1


T = TypeVar("T", bound="AdhocCharge")


@_attrs_define
class AdhocCharge:
    """One staff-added billing instruction for one customer — an instruction to bill, not a bill. Every time its schedule
    comes due it becomes an ordinary order line on an ordinary order.

    The staff-only fields (`internal_note`, `tax_note`, `created_by`, `created_reason`, `canceled_by`, `cancel_reason`)
    are present on the admin surface and absent from the customer's own read: one text field is written for them, the
    other is written about them.

        Attributes:
            id (UUID):
            org_id (UUID):
            description (str): What the CUSTOMER reads on their invoice, verbatim. The whole of what they are given to
                recognise the charge by — an unexplained charge is a chargeback.
            amount_minor (int): **NET**, in integer minor units of `currency`. Never a float and never a formatted string.
                Tax is added on top, never carved out.
            currency (str):
            taxable (bool): `false` means the supply is OUTSIDE THE SCOPE of VAT — a stated treatment on the invoice line,
                with `tax_note` giving the reason. It does not mean the tax seam was skipped.
            recurrence (AdhocChargeRecurrence):
            starts_on (datetime.date): The first billing date AND the anchor for every later one. An item starting on the
                31st bills on the 31st, or on that month's last day — never permanently on the 28th because February happened
                once.
            status (AdhocChargeStatus): `completed` and `canceled` are different facts: a one-off that billed has done its
                job; an item somebody stopped has not.
            created_at (datetime.datetime):
            renews_as (AdhocChargeRenewsAsType1 | None | Unset): Q321 — for an SEO add-on's renewal, the smaller tier of the
                same tool the customer chose to replace it with at the next renewal (`scheduleExtraTierSwitch`); `null`
                otherwise.
            kind (AdhocChargeKind | Unset): What the charge bills, as a name the dashboard shows in the customer's language
                above the `description` (DAY-0780). An allow-list read from the staff-only `subject_kind`: `compute_service` is
                a server's own price, `compute_server` an add-on bought for a server. Empty for a charge our team wrote by hand
                and for any kind a customer has no word for.
            discount_minor (int | Unset): The saving already taken off `amount_minor` — an SEO tool's yearly and 3-tool
                savings (D19), re-priced as the organisation's tool count crosses three. The renewal's invoice line shows
                `amount_minor + discount_minor` less this discount.
            ends_on (datetime.date | None | Unset): Inclusive. A date named here is billed, not skipped.
            next_charge_on (datetime.date | None | Unset): Null once the schedule is finished or the item was stopped.
            internal_note (str | Unset): Staff-only. Why WE added it. Never returned to a customer.
            tax_note (str | Unset): Staff-only. Why this supply is outside the scope of VAT.
            created_by (str | Unset): Staff-only. `actor_ref` of the person who added it.
            created_reason (str | Unset): Staff-only. The answer to a chargeback months from now.
            canceled_at (datetime.datetime | None | Unset):
            canceled_by (str | Unset):
            cancel_reason (str | Unset):
            invoice_lead_days (int | Unset): How many days BEFORE each due date the invoice is issued (0 = on the due date).
                An advance invoice is payable at once and is charged and chased only from the due date (s1014 MOVEBUILD,
                docs/1104 §6).
            tax_service_type (AdhocChargeTaxServiceType | Unset): Staff-only. The VAT classification; blank = the platform's
                answer for an ad-hoc item. `electronically_supplied` rates it as hosting at the customer's destination.
            subject_kind (str | Unset): Staff-only. What the charge bills — blank, `compute_service` (it IS the price of one
                of the customer's servers: unpaid on the suspend rung suspends that server, payment restores it), or a machine-
                written kind (`extra_purchase`, `compute_server`).
            subject_id (None | Unset | UUID): Staff-only.
    """

    id: UUID
    org_id: UUID
    description: str
    amount_minor: int
    currency: str
    taxable: bool
    recurrence: AdhocChargeRecurrence
    starts_on: datetime.date
    status: AdhocChargeStatus
    created_at: datetime.datetime
    renews_as: AdhocChargeRenewsAsType1 | None | Unset = UNSET
    kind: AdhocChargeKind | Unset = UNSET
    discount_minor: int | Unset = UNSET
    ends_on: datetime.date | None | Unset = UNSET
    next_charge_on: datetime.date | None | Unset = UNSET
    internal_note: str | Unset = UNSET
    tax_note: str | Unset = UNSET
    created_by: str | Unset = UNSET
    created_reason: str | Unset = UNSET
    canceled_at: datetime.datetime | None | Unset = UNSET
    canceled_by: str | Unset = UNSET
    cancel_reason: str | Unset = UNSET
    invoice_lead_days: int | Unset = UNSET
    tax_service_type: AdhocChargeTaxServiceType | Unset = UNSET
    subject_kind: str | Unset = UNSET
    subject_id: None | Unset | UUID = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.adhoc_charge_renews_as_type_1 import AdhocChargeRenewsAsType1  # noqa: PLC0415

        id = str(self.id)

        org_id = str(self.org_id)

        description = self.description

        amount_minor = self.amount_minor

        currency = self.currency

        taxable = self.taxable

        recurrence = self.recurrence.value

        starts_on = self.starts_on.isoformat()

        status = self.status.value

        created_at = self.created_at.isoformat()

        renews_as: dict[str, Any] | None | Unset
        if isinstance(self.renews_as, Unset):
            renews_as = UNSET
        elif isinstance(self.renews_as, AdhocChargeRenewsAsType1):
            renews_as = self.renews_as.to_dict()
        else:
            renews_as = self.renews_as

        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        discount_minor = self.discount_minor

        ends_on: None | str | Unset
        if isinstance(self.ends_on, Unset):
            ends_on = UNSET
        elif isinstance(self.ends_on, datetime.date):
            ends_on = self.ends_on.isoformat()
        else:
            ends_on = self.ends_on

        next_charge_on: None | str | Unset
        if isinstance(self.next_charge_on, Unset):
            next_charge_on = UNSET
        elif isinstance(self.next_charge_on, datetime.date):
            next_charge_on = self.next_charge_on.isoformat()
        else:
            next_charge_on = self.next_charge_on

        internal_note = self.internal_note

        tax_note = self.tax_note

        created_by = self.created_by

        created_reason = self.created_reason

        canceled_at: None | str | Unset
        if isinstance(self.canceled_at, Unset):
            canceled_at = UNSET
        elif isinstance(self.canceled_at, datetime.datetime):
            canceled_at = self.canceled_at.isoformat()
        else:
            canceled_at = self.canceled_at

        canceled_by = self.canceled_by

        cancel_reason = self.cancel_reason

        invoice_lead_days = self.invoice_lead_days

        tax_service_type: str | Unset = UNSET
        if not isinstance(self.tax_service_type, Unset):
            tax_service_type = self.tax_service_type.value

        subject_kind = self.subject_kind

        subject_id: None | str | Unset
        if isinstance(self.subject_id, Unset):
            subject_id = UNSET
        elif isinstance(self.subject_id, UUID):
            subject_id = str(self.subject_id)
        else:
            subject_id = self.subject_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "description": description,
                "amount_minor": amount_minor,
                "currency": currency,
                "taxable": taxable,
                "recurrence": recurrence,
                "starts_on": starts_on,
                "status": status,
                "created_at": created_at,
            }
        )
        if renews_as is not UNSET:
            field_dict["renews_as"] = renews_as
        if kind is not UNSET:
            field_dict["kind"] = kind
        if discount_minor is not UNSET:
            field_dict["discount_minor"] = discount_minor
        if ends_on is not UNSET:
            field_dict["ends_on"] = ends_on
        if next_charge_on is not UNSET:
            field_dict["next_charge_on"] = next_charge_on
        if internal_note is not UNSET:
            field_dict["internal_note"] = internal_note
        if tax_note is not UNSET:
            field_dict["tax_note"] = tax_note
        if created_by is not UNSET:
            field_dict["created_by"] = created_by
        if created_reason is not UNSET:
            field_dict["created_reason"] = created_reason
        if canceled_at is not UNSET:
            field_dict["canceled_at"] = canceled_at
        if canceled_by is not UNSET:
            field_dict["canceled_by"] = canceled_by
        if cancel_reason is not UNSET:
            field_dict["cancel_reason"] = cancel_reason
        if invoice_lead_days is not UNSET:
            field_dict["invoice_lead_days"] = invoice_lead_days
        if tax_service_type is not UNSET:
            field_dict["tax_service_type"] = tax_service_type
        if subject_kind is not UNSET:
            field_dict["subject_kind"] = subject_kind
        if subject_id is not UNSET:
            field_dict["subject_id"] = subject_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.adhoc_charge_renews_as_type_1 import AdhocChargeRenewsAsType1  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        description = d.pop("description")

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        taxable = d.pop("taxable")

        recurrence = AdhocChargeRecurrence(d.pop("recurrence"))

        starts_on = datetime.date.fromisoformat(d.pop("starts_on"))

        status = AdhocChargeStatus(d.pop("status"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_renews_as(data: object) -> AdhocChargeRenewsAsType1 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                renews_as_type_1 = AdhocChargeRenewsAsType1.from_dict(data)

                return renews_as_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdhocChargeRenewsAsType1 | None | Unset, data)

        renews_as = _parse_renews_as(d.pop("renews_as", UNSET))

        _kind = d.pop("kind", UNSET)
        kind: AdhocChargeKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = AdhocChargeKind(_kind)

        discount_minor = d.pop("discount_minor", UNSET)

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

        def _parse_next_charge_on(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                next_charge_on_type_0 = datetime.date.fromisoformat(data)

                return next_charge_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        next_charge_on = _parse_next_charge_on(d.pop("next_charge_on", UNSET))

        internal_note = d.pop("internal_note", UNSET)

        tax_note = d.pop("tax_note", UNSET)

        created_by = d.pop("created_by", UNSET)

        created_reason = d.pop("created_reason", UNSET)

        def _parse_canceled_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                canceled_at_type_0 = datetime.datetime.fromisoformat(data)

                return canceled_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        canceled_at = _parse_canceled_at(d.pop("canceled_at", UNSET))

        canceled_by = d.pop("canceled_by", UNSET)

        cancel_reason = d.pop("cancel_reason", UNSET)

        invoice_lead_days = d.pop("invoice_lead_days", UNSET)

        _tax_service_type = d.pop("tax_service_type", UNSET)
        tax_service_type: AdhocChargeTaxServiceType | Unset
        if isinstance(_tax_service_type, Unset):
            tax_service_type = UNSET
        else:
            tax_service_type = AdhocChargeTaxServiceType(_tax_service_type)

        subject_kind = d.pop("subject_kind", UNSET)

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

        adhoc_charge = cls(
            id=id,
            org_id=org_id,
            description=description,
            amount_minor=amount_minor,
            currency=currency,
            taxable=taxable,
            recurrence=recurrence,
            starts_on=starts_on,
            status=status,
            created_at=created_at,
            renews_as=renews_as,
            kind=kind,
            discount_minor=discount_minor,
            ends_on=ends_on,
            next_charge_on=next_charge_on,
            internal_note=internal_note,
            tax_note=tax_note,
            created_by=created_by,
            created_reason=created_reason,
            canceled_at=canceled_at,
            canceled_by=canceled_by,
            cancel_reason=cancel_reason,
            invoice_lead_days=invoice_lead_days,
            tax_service_type=tax_service_type,
            subject_kind=subject_kind,
            subject_id=subject_id,
        )

        adhoc_charge.additional_properties = d
        return adhoc_charge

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
