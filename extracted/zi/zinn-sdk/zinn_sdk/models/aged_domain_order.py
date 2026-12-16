from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.aged_domain_order_hold_reason import AgedDomainOrderHoldReason
from ..models.aged_domain_order_state import AgedDomainOrderState
from ..models.aged_domain_order_warning_code import AgedDomainOrderWarningCode

if TYPE_CHECKING:
    from ..models.aged_domain_order_destination import AgedDomainOrderDestination
    from ..models.aged_domain_order_transfer import AgedDomainOrderTransfer


T = TypeVar("T", bound="AgedDomainOrder")


@_attrs_define
class AgedDomainOrder:
    """
    Attributes:
        id (UUID):
        domain (str):
        aged_domain_id (UUID):
        state (AgedDomainOrderState):
        open_ (bool): Whether this order holds the domain now.
        price_minor (int): USD cents; the supplier list price quoted, no markup (D55).
        currency (str):
        destination (AgedDomainOrderDestination):
        transfer (AgedDomainOrderTransfer): AGEDORDER r3 (owner 2026-12-14): the transfer code (EPP/auth code) the
            supplier gave us for this domain. `code_ready` means staff entered it (kept in Vault, never in this payload).
            For `destination.kind: code` the buyer reads it with `POST /v1/marketplace/aged-domain-orders/{id}/transfer-
            code`; for `zinn` staff use it to move the domain into the buyer's Zinn® account. AGEDORDER r6: saving the code
            on a `zinn` order starts the transfer-in automatically; it is delivered when the transfer completes and the
            buyer's owner details are on the domain (a failure is held for staff, never refunded).
        order_id (None | UUID):
        ticket_id (None | UUID):
        hold_expires_at (datetime.datetime):
        delivered_at (datetime.datetime | None):
        created_at (datetime.datetime):
        warning_code (AgedDomainOrderWarningCode): ZH-AGEDV2HELDVIS (2026-12-15): the order's warning as a stable code;
            `null` = none (a re-check after payment that confirms the domain clears it). `unconfirmed` = the supplier did
            not answer when it was ordered or re-checked (owner ruling: never stop sales); `another_open_order` = another
            open order was seen on it; `price_rose` = the supplier price rose after payment (we still buy it at the price
            you paid). The staff text behind it is never sent to a client.
        held (bool): ZH-AGEDV2HELDVIS: the order is on hold for staff. Nothing is refunded automatically; staff offer a
            similar domain or Zinn® credit (owner rule).
        hold_reason (AgedDomainOrderHoldReason): Why it is held; `null` when `held` is false. `sold_after_payment` = the
            supplier sold it before we could buy it; `owner_details_needed` = complete the default domain owner details
            (`PUT /v1/domains/default-registrant`); `transfer_failed` = the transfer into the buyer's Zinn® account stalled
            and staff are on it; `fulfilment_hold` = any other hold on the order line.
    """

    id: UUID
    domain: str
    aged_domain_id: UUID
    state: AgedDomainOrderState
    open_: bool
    price_minor: int
    currency: str
    destination: AgedDomainOrderDestination
    transfer: AgedDomainOrderTransfer
    order_id: None | UUID
    ticket_id: None | UUID
    hold_expires_at: datetime.datetime
    delivered_at: datetime.datetime | None
    created_at: datetime.datetime
    warning_code: AgedDomainOrderWarningCode
    held: bool
    hold_reason: AgedDomainOrderHoldReason
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        domain = self.domain

        aged_domain_id = str(self.aged_domain_id)

        state = self.state.value

        open_ = self.open_

        price_minor = self.price_minor

        currency = self.currency

        destination = self.destination.to_dict()

        transfer = self.transfer.to_dict()

        order_id: None | str
        if isinstance(self.order_id, UUID):
            order_id = str(self.order_id)
        else:
            order_id = self.order_id

        ticket_id: None | str
        if isinstance(self.ticket_id, UUID):
            ticket_id = str(self.ticket_id)
        else:
            ticket_id = self.ticket_id

        hold_expires_at = self.hold_expires_at.isoformat()

        delivered_at: None | str
        if isinstance(self.delivered_at, datetime.datetime):
            delivered_at = self.delivered_at.isoformat()
        else:
            delivered_at = self.delivered_at

        created_at = self.created_at.isoformat()

        warning_code = self.warning_code.value

        held = self.held

        hold_reason = self.hold_reason.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "domain": domain,
                "aged_domain_id": aged_domain_id,
                "state": state,
                "open": open_,
                "price_minor": price_minor,
                "currency": currency,
                "destination": destination,
                "transfer": transfer,
                "order_id": order_id,
                "ticket_id": ticket_id,
                "hold_expires_at": hold_expires_at,
                "delivered_at": delivered_at,
                "created_at": created_at,
                "warning_code": warning_code,
                "held": held,
                "hold_reason": hold_reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.aged_domain_order_destination import AgedDomainOrderDestination  # noqa: PLC0415
        from ..models.aged_domain_order_transfer import AgedDomainOrderTransfer  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        domain = d.pop("domain")

        aged_domain_id = UUID(d.pop("aged_domain_id"))

        state = AgedDomainOrderState(d.pop("state"))

        open_ = d.pop("open")

        price_minor = d.pop("price_minor")

        currency = d.pop("currency")

        destination = AgedDomainOrderDestination.from_dict(d.pop("destination"))

        transfer = AgedDomainOrderTransfer.from_dict(d.pop("transfer"))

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

        def _parse_ticket_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ticket_id_type_0 = UUID(data)

                return ticket_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        ticket_id = _parse_ticket_id(d.pop("ticket_id"))

        hold_expires_at = datetime.datetime.fromisoformat(d.pop("hold_expires_at"))

        def _parse_delivered_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                delivered_at_type_0 = datetime.datetime.fromisoformat(data)

                return delivered_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        delivered_at = _parse_delivered_at(d.pop("delivered_at"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        warning_code = AgedDomainOrderWarningCode(d.pop("warning_code"))

        held = d.pop("held")

        hold_reason = AgedDomainOrderHoldReason(d.pop("hold_reason"))

        aged_domain_order = cls(
            id=id,
            domain=domain,
            aged_domain_id=aged_domain_id,
            state=state,
            open_=open_,
            price_minor=price_minor,
            currency=currency,
            destination=destination,
            transfer=transfer,
            order_id=order_id,
            ticket_id=ticket_id,
            hold_expires_at=hold_expires_at,
            delivered_at=delivered_at,
            created_at=created_at,
            warning_code=warning_code,
            held=held,
            hold_reason=hold_reason,
        )

        aged_domain_order.additional_properties = d
        return aged_domain_order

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
