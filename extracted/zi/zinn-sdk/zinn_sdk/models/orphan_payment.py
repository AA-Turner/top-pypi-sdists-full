from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.orphan_payment_kind import OrphanPaymentKind
from ..models.orphan_payment_provider import OrphanPaymentProvider
from ..models.orphan_payment_state import OrphanPaymentState

if TYPE_CHECKING:
    from ..models.orphan_payment_details import OrphanPaymentDetails


T = TypeVar("T", bound="OrphanPayment")


@_attrs_define
class OrphanPayment:
    """One payment (or live provider subscription) we could not attach to a customer. Money is integer minor units + ISO
    code (§2.8). Not tenant data: it belongs to no org until staff link it.

        Attributes:
            id (UUID):
            kind (OrphanPaymentKind): `surplus` (DOUBLEPAY): a second payment for an order another payment (or account
                credit) had already paid. HELD for staff: credit it to the order's own account (link, with that org) or ignore
                it with a reason of 20+ characters; a refund to the source is refused (`422
                refusal.orphanPayment.surplusCreditOnly`), as refunds are account credit only.
            provider (OrphanPaymentProvider):
            provider_ref (str): Stripe intent, PayPal capture or sale, NOWPayments invoice.
            subscription_ref (str): PayPal agreement / NOWPayments subscription, when the money came from one.
            event_type (str):
            claimed_org_id (str): What the payload named. It may not exist; it is never a scope.
            amount_minor (int | None):
            currency (str): ISO 4217; empty when the provider did not say.
            reason (str):
            payer_email (str):
            livemode (bool):
            state (OrphanPaymentState):
            linked_org_id (None | UUID):
            refund_ref (str):
            subscription_cancelled_at (datetime.datetime | None):
            resolution_note (str):
            resolved_by (str):
            resolved_at (datetime.datetime | None):
            first_seen_at (datetime.datetime):
            last_seen_at (datetime.datetime):
            times_seen (int):
            order_id (None | UUID): The order a `surplus` row paid twice; null on every other kind.
            details (OrphanPaymentDetails): The provider's own figures for a `surplus` row (crypto: what actually arrived,
                pay currency and amount, the quote). Empty on every other kind.
    """

    id: UUID
    kind: OrphanPaymentKind
    provider: OrphanPaymentProvider
    provider_ref: str
    subscription_ref: str
    event_type: str
    claimed_org_id: str
    amount_minor: int | None
    currency: str
    reason: str
    payer_email: str
    livemode: bool
    state: OrphanPaymentState
    linked_org_id: None | UUID
    refund_ref: str
    subscription_cancelled_at: datetime.datetime | None
    resolution_note: str
    resolved_by: str
    resolved_at: datetime.datetime | None
    first_seen_at: datetime.datetime
    last_seen_at: datetime.datetime
    times_seen: int
    order_id: None | UUID
    details: OrphanPaymentDetails
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind.value

        provider = self.provider.value

        provider_ref = self.provider_ref

        subscription_ref = self.subscription_ref

        event_type = self.event_type

        claimed_org_id = self.claimed_org_id

        amount_minor: int | None
        amount_minor = self.amount_minor

        currency = self.currency

        reason = self.reason

        payer_email = self.payer_email

        livemode = self.livemode

        state = self.state.value

        linked_org_id: None | str
        if isinstance(self.linked_org_id, UUID):
            linked_org_id = str(self.linked_org_id)
        else:
            linked_org_id = self.linked_org_id

        refund_ref = self.refund_ref

        subscription_cancelled_at: None | str
        if isinstance(self.subscription_cancelled_at, datetime.datetime):
            subscription_cancelled_at = self.subscription_cancelled_at.isoformat()
        else:
            subscription_cancelled_at = self.subscription_cancelled_at

        resolution_note = self.resolution_note

        resolved_by = self.resolved_by

        resolved_at: None | str
        if isinstance(self.resolved_at, datetime.datetime):
            resolved_at = self.resolved_at.isoformat()
        else:
            resolved_at = self.resolved_at

        first_seen_at = self.first_seen_at.isoformat()

        last_seen_at = self.last_seen_at.isoformat()

        times_seen = self.times_seen

        order_id: None | str
        if isinstance(self.order_id, UUID):
            order_id = str(self.order_id)
        else:
            order_id = self.order_id

        details = self.details.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "provider": provider,
                "provider_ref": provider_ref,
                "subscription_ref": subscription_ref,
                "event_type": event_type,
                "claimed_org_id": claimed_org_id,
                "amount_minor": amount_minor,
                "currency": currency,
                "reason": reason,
                "payer_email": payer_email,
                "livemode": livemode,
                "state": state,
                "linked_org_id": linked_org_id,
                "refund_ref": refund_ref,
                "subscription_cancelled_at": subscription_cancelled_at,
                "resolution_note": resolution_note,
                "resolved_by": resolved_by,
                "resolved_at": resolved_at,
                "first_seen_at": first_seen_at,
                "last_seen_at": last_seen_at,
                "times_seen": times_seen,
                "order_id": order_id,
                "details": details,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.orphan_payment_details import OrphanPaymentDetails  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = OrphanPaymentKind(d.pop("kind"))

        provider = OrphanPaymentProvider(d.pop("provider"))

        provider_ref = d.pop("provider_ref")

        subscription_ref = d.pop("subscription_ref")

        event_type = d.pop("event_type")

        claimed_org_id = d.pop("claimed_org_id")

        def _parse_amount_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        amount_minor = _parse_amount_minor(d.pop("amount_minor"))

        currency = d.pop("currency")

        reason = d.pop("reason")

        payer_email = d.pop("payer_email")

        livemode = d.pop("livemode")

        state = OrphanPaymentState(d.pop("state"))

        def _parse_linked_org_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                linked_org_id_type_0 = UUID(data)

                return linked_org_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        linked_org_id = _parse_linked_org_id(d.pop("linked_org_id"))

        refund_ref = d.pop("refund_ref")

        def _parse_subscription_cancelled_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                subscription_cancelled_at_type_0 = datetime.datetime.fromisoformat(data)

                return subscription_cancelled_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        subscription_cancelled_at = _parse_subscription_cancelled_at(d.pop("subscription_cancelled_at"))

        resolution_note = d.pop("resolution_note")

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

        first_seen_at = datetime.datetime.fromisoformat(d.pop("first_seen_at"))

        last_seen_at = datetime.datetime.fromisoformat(d.pop("last_seen_at"))

        times_seen = d.pop("times_seen")

        def _parse_order_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                order_id_type_0 = UUID(data)

                return order_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        order_id = _parse_order_id(d.pop("order_id"))

        details = OrphanPaymentDetails.from_dict(d.pop("details"))

        orphan_payment = cls(
            id=id,
            kind=kind,
            provider=provider,
            provider_ref=provider_ref,
            subscription_ref=subscription_ref,
            event_type=event_type,
            claimed_org_id=claimed_org_id,
            amount_minor=amount_minor,
            currency=currency,
            reason=reason,
            payer_email=payer_email,
            livemode=livemode,
            state=state,
            linked_org_id=linked_org_id,
            refund_ref=refund_ref,
            subscription_cancelled_at=subscription_cancelled_at,
            resolution_note=resolution_note,
            resolved_by=resolved_by,
            resolved_at=resolved_at,
            first_seen_at=first_seen_at,
            last_seen_at=last_seen_at,
            times_seen=times_seen,
            order_id=order_id,
            details=details,
        )

        orphan_payment.additional_properties = d
        return orphan_payment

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
