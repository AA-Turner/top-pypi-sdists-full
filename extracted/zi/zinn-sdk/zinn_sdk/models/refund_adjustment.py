from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.refund_adjustment_kind import RefundAdjustmentKind
from ..models.refund_adjustment_source import RefundAdjustmentSource
from ..models.refund_adjustment_state import RefundAdjustmentState

T = TypeVar("T", bound="RefundAdjustment")


@_attrs_define
class RefundAdjustment:
    """One refund or lost chargeback and exactly what it did to the plan it paid for. Money is integer minor units + ISO
    code (§2.8). Unique per provider refund id: the same refund never shortens a plan twice.

        Attributes:
            id (UUID):
            provider (str): stripe, paypal, or the payment's driver for a platform refund.
            refund_ref (str): The provider's refund id, `dispute:<id>`, or `platform:<key>` for a wallet-only refund.
            kind (RefundAdjustmentKind):
            payment_ref (str):
            subscription_ref (str):
            customer_org_id (None | UUID):
            subscription_id (None | UUID):
            amount_minor (int | None):
            captured_minor (int | None):
            currency (str):
            occurred_at (datetime.datetime | None):
            state (RefundAdjustmentState):
            full_refund (bool):
            seconds_removed (int):
            period_end_before (datetime.datetime | None):
            period_end_after (datetime.datetime | None):
            auto_renew_before (bool | None):
            auto_renew_after (bool | None):
            source (RefundAdjustmentSource):
            note (str): Why it was skipped or held, or what was done.
            resolved_by (str):
            resolved_at (datetime.datetime | None):
            created_at (datetime.datetime):
    """

    id: UUID
    provider: str
    refund_ref: str
    kind: RefundAdjustmentKind
    payment_ref: str
    subscription_ref: str
    customer_org_id: None | UUID
    subscription_id: None | UUID
    amount_minor: int | None
    captured_minor: int | None
    currency: str
    occurred_at: datetime.datetime | None
    state: RefundAdjustmentState
    full_refund: bool
    seconds_removed: int
    period_end_before: datetime.datetime | None
    period_end_after: datetime.datetime | None
    auto_renew_before: bool | None
    auto_renew_after: bool | None
    source: RefundAdjustmentSource
    note: str
    resolved_by: str
    resolved_at: datetime.datetime | None
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        provider = self.provider

        refund_ref = self.refund_ref

        kind = self.kind.value

        payment_ref = self.payment_ref

        subscription_ref = self.subscription_ref

        customer_org_id: None | str
        if isinstance(self.customer_org_id, UUID):
            customer_org_id = str(self.customer_org_id)
        else:
            customer_org_id = self.customer_org_id

        subscription_id: None | str
        if isinstance(self.subscription_id, UUID):
            subscription_id = str(self.subscription_id)
        else:
            subscription_id = self.subscription_id

        amount_minor: int | None
        amount_minor = self.amount_minor

        captured_minor: int | None
        captured_minor = self.captured_minor

        currency = self.currency

        occurred_at: None | str
        if isinstance(self.occurred_at, datetime.datetime):
            occurred_at = self.occurred_at.isoformat()
        else:
            occurred_at = self.occurred_at

        state = self.state.value

        full_refund = self.full_refund

        seconds_removed = self.seconds_removed

        period_end_before: None | str
        if isinstance(self.period_end_before, datetime.datetime):
            period_end_before = self.period_end_before.isoformat()
        else:
            period_end_before = self.period_end_before

        period_end_after: None | str
        if isinstance(self.period_end_after, datetime.datetime):
            period_end_after = self.period_end_after.isoformat()
        else:
            period_end_after = self.period_end_after

        auto_renew_before: bool | None
        auto_renew_before = self.auto_renew_before

        auto_renew_after: bool | None
        auto_renew_after = self.auto_renew_after

        source = self.source.value

        note = self.note

        resolved_by = self.resolved_by

        resolved_at: None | str
        if isinstance(self.resolved_at, datetime.datetime):
            resolved_at = self.resolved_at.isoformat()
        else:
            resolved_at = self.resolved_at

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "provider": provider,
                "refund_ref": refund_ref,
                "kind": kind,
                "payment_ref": payment_ref,
                "subscription_ref": subscription_ref,
                "customer_org_id": customer_org_id,
                "subscription_id": subscription_id,
                "amount_minor": amount_minor,
                "captured_minor": captured_minor,
                "currency": currency,
                "occurred_at": occurred_at,
                "state": state,
                "full_refund": full_refund,
                "seconds_removed": seconds_removed,
                "period_end_before": period_end_before,
                "period_end_after": period_end_after,
                "auto_renew_before": auto_renew_before,
                "auto_renew_after": auto_renew_after,
                "source": source,
                "note": note,
                "resolved_by": resolved_by,
                "resolved_at": resolved_at,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        provider = d.pop("provider")

        refund_ref = d.pop("refund_ref")

        kind = RefundAdjustmentKind(d.pop("kind"))

        payment_ref = d.pop("payment_ref")

        subscription_ref = d.pop("subscription_ref")

        def _parse_customer_org_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                customer_org_id_type_0 = UUID(data)

                return customer_org_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        customer_org_id = _parse_customer_org_id(d.pop("customer_org_id"))

        def _parse_subscription_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                subscription_id_type_0 = UUID(data)

                return subscription_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        subscription_id = _parse_subscription_id(d.pop("subscription_id"))

        def _parse_amount_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        amount_minor = _parse_amount_minor(d.pop("amount_minor"))

        def _parse_captured_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        captured_minor = _parse_captured_minor(d.pop("captured_minor"))

        currency = d.pop("currency")

        def _parse_occurred_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                occurred_at_type_0 = datetime.datetime.fromisoformat(data)

                return occurred_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        occurred_at = _parse_occurred_at(d.pop("occurred_at"))

        state = RefundAdjustmentState(d.pop("state"))

        full_refund = d.pop("full_refund")

        seconds_removed = d.pop("seconds_removed")

        def _parse_period_end_before(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                period_end_before_type_0 = datetime.datetime.fromisoformat(data)

                return period_end_before_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        period_end_before = _parse_period_end_before(d.pop("period_end_before"))

        def _parse_period_end_after(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                period_end_after_type_0 = datetime.datetime.fromisoformat(data)

                return period_end_after_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        period_end_after = _parse_period_end_after(d.pop("period_end_after"))

        def _parse_auto_renew_before(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        auto_renew_before = _parse_auto_renew_before(d.pop("auto_renew_before"))

        def _parse_auto_renew_after(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        auto_renew_after = _parse_auto_renew_after(d.pop("auto_renew_after"))

        source = RefundAdjustmentSource(d.pop("source"))

        note = d.pop("note")

        resolved_by = d.pop("resolved_by")

        def _parse_resolved_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                resolved_at_type_0 = datetime.datetime.fromisoformat(data)

                return resolved_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        resolved_at = _parse_resolved_at(d.pop("resolved_at"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        refund_adjustment = cls(
            id=id,
            provider=provider,
            refund_ref=refund_ref,
            kind=kind,
            payment_ref=payment_ref,
            subscription_ref=subscription_ref,
            customer_org_id=customer_org_id,
            subscription_id=subscription_id,
            amount_minor=amount_minor,
            captured_minor=captured_minor,
            currency=currency,
            occurred_at=occurred_at,
            state=state,
            full_refund=full_refund,
            seconds_removed=seconds_removed,
            period_end_before=period_end_before,
            period_end_after=period_end_after,
            auto_renew_before=auto_renew_before,
            auto_renew_after=auto_renew_after,
            source=source,
            note=note,
            resolved_by=resolved_by,
            resolved_at=resolved_at,
            created_at=created_at,
        )

        refund_adjustment.additional_properties = d
        return refund_adjustment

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
