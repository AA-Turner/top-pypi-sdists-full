from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.aged_domain_order_state import AgedDomainOrderState

if TYPE_CHECKING:
    from ..models.aged_domain_order_destination import AgedDomainOrderDestination
    from ..models.aged_domain_order_staff_checks_item import AgedDomainOrderStaffChecksItem
    from ..models.aged_domain_order_staff_metrics import AgedDomainOrderStaffMetrics


T = TypeVar("T", bound="AgedDomainOrderStaff")


@_attrs_define
class AgedDomainOrderStaff:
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
        order_id (None | UUID):
        ticket_id (None | UUID):
        hold_expires_at (datetime.datetime):
        delivered_at (datetime.datetime | None):
        created_at (datetime.datetime):
        org_id (UUID):
        metrics (AgedDomainOrderStaffMetrics):
        checks (list[AgedDomainOrderStaffChecksItem]):
        warning (str):
    """

    id: UUID
    domain: str
    aged_domain_id: UUID
    state: AgedDomainOrderState
    open_: bool
    price_minor: int
    currency: str
    destination: AgedDomainOrderDestination
    order_id: None | UUID
    ticket_id: None | UUID
    hold_expires_at: datetime.datetime
    delivered_at: datetime.datetime | None
    created_at: datetime.datetime
    org_id: UUID
    metrics: AgedDomainOrderStaffMetrics
    checks: list[AgedDomainOrderStaffChecksItem]
    warning: str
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

        org_id = str(self.org_id)

        metrics = self.metrics.to_dict()

        checks = []
        for checks_item_data in self.checks:
            checks_item = checks_item_data.to_dict()
            checks.append(checks_item)

        warning = self.warning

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
                "order_id": order_id,
                "ticket_id": ticket_id,
                "hold_expires_at": hold_expires_at,
                "delivered_at": delivered_at,
                "created_at": created_at,
                "org_id": org_id,
                "metrics": metrics,
                "checks": checks,
                "warning": warning,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.aged_domain_order_destination import AgedDomainOrderDestination  # noqa: PLC0415
        from ..models.aged_domain_order_staff_checks_item import AgedDomainOrderStaffChecksItem  # noqa: PLC0415
        from ..models.aged_domain_order_staff_metrics import AgedDomainOrderStaffMetrics  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        domain = d.pop("domain")

        aged_domain_id = UUID(d.pop("aged_domain_id"))

        state = AgedDomainOrderState(d.pop("state"))

        open_ = d.pop("open")

        price_minor = d.pop("price_minor")

        currency = d.pop("currency")

        destination = AgedDomainOrderDestination.from_dict(d.pop("destination"))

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

        org_id = UUID(d.pop("org_id"))

        metrics = AgedDomainOrderStaffMetrics.from_dict(d.pop("metrics"))

        checks = []
        _checks = d.pop("checks")
        for checks_item_data in _checks:
            checks_item = AgedDomainOrderStaffChecksItem.from_dict(checks_item_data)

            checks.append(checks_item)

        warning = d.pop("warning")

        aged_domain_order_staff = cls(
            id=id,
            domain=domain,
            aged_domain_id=aged_domain_id,
            state=state,
            open_=open_,
            price_minor=price_minor,
            currency=currency,
            destination=destination,
            order_id=order_id,
            ticket_id=ticket_id,
            hold_expires_at=hold_expires_at,
            delivered_at=delivered_at,
            created_at=created_at,
            org_id=org_id,
            metrics=metrics,
            checks=checks,
            warning=warning,
        )

        aged_domain_order_staff.additional_properties = d
        return aged_domain_order_staff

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
