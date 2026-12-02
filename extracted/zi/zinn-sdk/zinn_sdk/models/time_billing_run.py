from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.time_billing_run_reconcile_state import TimeBillingRunReconcileState
from ..models.time_billing_run_status import TimeBillingRunStatus
from ..models.time_billing_run_trigger import TimeBillingRunTrigger
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.time_billing_run_actual import TimeBillingRunActual
    from ..models.time_checkout_bill import TimeCheckoutBill


T = TypeVar("T", bound="TimeBillingRun")


@_attrs_define
class TimeBillingRun:
    """
    Attributes:
        id (UUID):
        currency (str):
        trigger (TimeBillingRunTrigger):
        status (TimeBillingRunStatus): `claimed` is the state between claiming the time and the invoicing suite's reply
            — a process that dies there leaves one, and the recovery pass finishes it with the same derived key. `released`
            means the draft was voided and the time went back into the unbilled pool.
        subtotal_minor (int): Our own exact arithmetic, before tax. What the invoice is reconciled against.
        minutes_total (int):
        created_at (datetime.datetime):
        client_id (None | Unset | UUID):
        period_start (datetime.date | None | Unset):
        period_end (datetime.date | None | Unset):
        duration_label (str | Unset):
        entry_count (int | Unset):
        fixed_line_count (int | Unset):
        invoice_id (None | Unset | UUID):
        invoice_number (None | str | Unset):
        invoice_created (bool | Unset): FALSE means the invoicing suite's idempotency key fired and handed back an
            invoice an earlier attempt had already raised. Surfaced rather than hidden: it is the observable that says the
            double-bill guard did its job, and without it a retry storm is indistinguishable from correct operation.
        reconcile_state (TimeBillingRunReconcileState | Unset): Whether the invoice's total for these lines equals our
            own arithmetic **exactly**. There is no "close enough": both sides compute from the same two integers, so any
            difference is real. `mismatch` means do not send this draft. `unavailable` means the totals could not be read
            back — not established, never a pass.
        reconcile_detail (str | Unset):
        invoiced_at (datetime.datetime | None | Unset):
        released_at (datetime.datetime | None | Unset):
        last_error (str | Unset):
        checkout_bill (None | TimeCheckoutBill | Unset): `null` for an agency invoice. For Zinn®'s own organisation, the
            bill this run raised on Zinn®'s checkout (docs/670 §3), with its own net, tax and gross.
        actual (TimeBillingRunActual | Unset): What this run actually consumed, derived from the time entries rather
            than read off the run's stored columns — so a divergence is visible on the screen.
    """

    id: UUID
    currency: str
    trigger: TimeBillingRunTrigger
    status: TimeBillingRunStatus
    subtotal_minor: int
    minutes_total: int
    created_at: datetime.datetime
    client_id: None | Unset | UUID = UNSET
    period_start: datetime.date | None | Unset = UNSET
    period_end: datetime.date | None | Unset = UNSET
    duration_label: str | Unset = UNSET
    entry_count: int | Unset = UNSET
    fixed_line_count: int | Unset = UNSET
    invoice_id: None | Unset | UUID = UNSET
    invoice_number: None | str | Unset = UNSET
    invoice_created: bool | Unset = UNSET
    reconcile_state: TimeBillingRunReconcileState | Unset = UNSET
    reconcile_detail: str | Unset = UNSET
    invoiced_at: datetime.datetime | None | Unset = UNSET
    released_at: datetime.datetime | None | Unset = UNSET
    last_error: str | Unset = UNSET
    checkout_bill: None | TimeCheckoutBill | Unset = UNSET
    actual: TimeBillingRunActual | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        from ..models.time_checkout_bill import TimeCheckoutBill  # noqa: PLC0415

        id = str(self.id)

        currency = self.currency

        trigger = self.trigger.value

        status = self.status.value

        subtotal_minor = self.subtotal_minor

        minutes_total = self.minutes_total

        created_at = self.created_at.isoformat()

        client_id: None | str | Unset
        if isinstance(self.client_id, Unset):
            client_id = UNSET
        elif isinstance(self.client_id, UUID):
            client_id = str(self.client_id)
        else:
            client_id = self.client_id

        period_start: None | str | Unset
        if isinstance(self.period_start, Unset):
            period_start = UNSET
        elif isinstance(self.period_start, datetime.date):
            period_start = self.period_start.isoformat()
        else:
            period_start = self.period_start

        period_end: None | str | Unset
        if isinstance(self.period_end, Unset):
            period_end = UNSET
        elif isinstance(self.period_end, datetime.date):
            period_end = self.period_end.isoformat()
        else:
            period_end = self.period_end

        duration_label = self.duration_label

        entry_count = self.entry_count

        fixed_line_count = self.fixed_line_count

        invoice_id: None | str | Unset
        if isinstance(self.invoice_id, Unset):
            invoice_id = UNSET
        elif isinstance(self.invoice_id, UUID):
            invoice_id = str(self.invoice_id)
        else:
            invoice_id = self.invoice_id

        invoice_number: None | str | Unset
        if isinstance(self.invoice_number, Unset):
            invoice_number = UNSET
        else:
            invoice_number = self.invoice_number

        invoice_created = self.invoice_created

        reconcile_state: str | Unset = UNSET
        if not isinstance(self.reconcile_state, Unset):
            reconcile_state = self.reconcile_state.value

        reconcile_detail = self.reconcile_detail

        invoiced_at: None | str | Unset
        if isinstance(self.invoiced_at, Unset):
            invoiced_at = UNSET
        elif isinstance(self.invoiced_at, datetime.datetime):
            invoiced_at = self.invoiced_at.isoformat()
        else:
            invoiced_at = self.invoiced_at

        released_at: None | str | Unset
        if isinstance(self.released_at, Unset):
            released_at = UNSET
        elif isinstance(self.released_at, datetime.datetime):
            released_at = self.released_at.isoformat()
        else:
            released_at = self.released_at

        last_error = self.last_error

        checkout_bill: dict[str, Any] | None | Unset
        if isinstance(self.checkout_bill, Unset):
            checkout_bill = UNSET
        elif isinstance(self.checkout_bill, TimeCheckoutBill):
            checkout_bill = self.checkout_bill.to_dict()
        else:
            checkout_bill = self.checkout_bill

        actual: dict[str, Any] | Unset = UNSET
        if not isinstance(self.actual, Unset):
            actual = self.actual.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "currency": currency,
                "trigger": trigger,
                "status": status,
                "subtotal_minor": subtotal_minor,
                "minutes_total": minutes_total,
                "created_at": created_at,
            }
        )
        if client_id is not UNSET:
            field_dict["client_id"] = client_id
        if period_start is not UNSET:
            field_dict["period_start"] = period_start
        if period_end is not UNSET:
            field_dict["period_end"] = period_end
        if duration_label is not UNSET:
            field_dict["duration_label"] = duration_label
        if entry_count is not UNSET:
            field_dict["entry_count"] = entry_count
        if fixed_line_count is not UNSET:
            field_dict["fixed_line_count"] = fixed_line_count
        if invoice_id is not UNSET:
            field_dict["invoice_id"] = invoice_id
        if invoice_number is not UNSET:
            field_dict["invoice_number"] = invoice_number
        if invoice_created is not UNSET:
            field_dict["invoice_created"] = invoice_created
        if reconcile_state is not UNSET:
            field_dict["reconcile_state"] = reconcile_state
        if reconcile_detail is not UNSET:
            field_dict["reconcile_detail"] = reconcile_detail
        if invoiced_at is not UNSET:
            field_dict["invoiced_at"] = invoiced_at
        if released_at is not UNSET:
            field_dict["released_at"] = released_at
        if last_error is not UNSET:
            field_dict["last_error"] = last_error
        if checkout_bill is not UNSET:
            field_dict["checkout_bill"] = checkout_bill
        if actual is not UNSET:
            field_dict["actual"] = actual

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.time_billing_run_actual import TimeBillingRunActual  # noqa: PLC0415
        from ..models.time_checkout_bill import TimeCheckoutBill  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        currency = d.pop("currency")

        trigger = TimeBillingRunTrigger(d.pop("trigger"))

        status = TimeBillingRunStatus(d.pop("status"))

        subtotal_minor = d.pop("subtotal_minor")

        minutes_total = d.pop("minutes_total")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_client_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                client_id_type_0 = UUID(data)

                return client_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        client_id = _parse_client_id(d.pop("client_id", UNSET))

        def _parse_period_start(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                period_start_type_0 = datetime.date.fromisoformat(data)

                return period_start_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        period_start = _parse_period_start(d.pop("period_start", UNSET))

        def _parse_period_end(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                period_end_type_0 = datetime.date.fromisoformat(data)

                return period_end_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        period_end = _parse_period_end(d.pop("period_end", UNSET))

        duration_label = d.pop("duration_label", UNSET)

        entry_count = d.pop("entry_count", UNSET)

        fixed_line_count = d.pop("fixed_line_count", UNSET)

        def _parse_invoice_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                invoice_id_type_0 = UUID(data)

                return invoice_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        invoice_id = _parse_invoice_id(d.pop("invoice_id", UNSET))

        def _parse_invoice_number(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        invoice_number = _parse_invoice_number(d.pop("invoice_number", UNSET))

        invoice_created = d.pop("invoice_created", UNSET)

        _reconcile_state = d.pop("reconcile_state", UNSET)
        reconcile_state: TimeBillingRunReconcileState | Unset
        if isinstance(_reconcile_state, Unset):
            reconcile_state = UNSET
        else:
            reconcile_state = TimeBillingRunReconcileState(_reconcile_state)

        reconcile_detail = d.pop("reconcile_detail", UNSET)

        def _parse_invoiced_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                invoiced_at_type_0 = datetime.datetime.fromisoformat(data)

                return invoiced_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        invoiced_at = _parse_invoiced_at(d.pop("invoiced_at", UNSET))

        def _parse_released_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                released_at_type_0 = datetime.datetime.fromisoformat(data)

                return released_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        released_at = _parse_released_at(d.pop("released_at", UNSET))

        last_error = d.pop("last_error", UNSET)

        def _parse_checkout_bill(data: object) -> None | TimeCheckoutBill | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                checkout_bill_type_1 = TimeCheckoutBill.from_dict(data)

                return checkout_bill_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | TimeCheckoutBill | Unset, data)

        checkout_bill = _parse_checkout_bill(d.pop("checkout_bill", UNSET))

        _actual = d.pop("actual", UNSET)
        actual: TimeBillingRunActual | Unset
        if isinstance(_actual, Unset):
            actual = UNSET
        else:
            actual = TimeBillingRunActual.from_dict(_actual)

        time_billing_run = cls(
            id=id,
            currency=currency,
            trigger=trigger,
            status=status,
            subtotal_minor=subtotal_minor,
            minutes_total=minutes_total,
            created_at=created_at,
            client_id=client_id,
            period_start=period_start,
            period_end=period_end,
            duration_label=duration_label,
            entry_count=entry_count,
            fixed_line_count=fixed_line_count,
            invoice_id=invoice_id,
            invoice_number=invoice_number,
            invoice_created=invoice_created,
            reconcile_state=reconcile_state,
            reconcile_detail=reconcile_detail,
            invoiced_at=invoiced_at,
            released_at=released_at,
            last_error=last_error,
            checkout_bill=checkout_bill,
            actual=actual,
        )

        return time_billing_run
