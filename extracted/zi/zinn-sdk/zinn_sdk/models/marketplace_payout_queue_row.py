from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.marketplace_payout_queue_destination import MarketplacePayoutQueueDestination
    from ..models.marketplace_payout_queue_rail import MarketplacePayoutQueueRail
    from ..models.marketplace_payout_queue_run import MarketplacePayoutQueueRun
    from ..models.marketplace_payout_queue_vendor import MarketplacePayoutQueueVendor


T = TypeVar("T", bound="MarketplacePayoutQueueRow")


@_attrs_define
class MarketplacePayoutQueueRow:
    """One held payout, as the operator working the queue needs to read it.

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        vendor (MarketplacePayoutQueueVendor):
        amount_minor (int): Integer minor units (CLAUDE.md §2.8) — never a float, never a decimal string.
        currency (str):
        rail (MarketplacePayoutQueueRail | None): Null only where a payout was held before a rail was resolved.
        hold_reason (str): The named reason (never free text) — `awaiting_manual_send` for this queue.
        note (str): What the runner recorded, e.g. which rail had no registered driver.
        created_at (datetime.datetime):
        waiting_hours (float): How long this seller has been waiting. The number the alerts threshold on.
        destination (MarketplacePayoutQueueDestination | None): ⛔ Null is a real distinction, not a missing value:
            account credit has no destination by design, and a payout held for `no_destination` has none because that IS its
            reason. An empty string would make both indistinguishable from a masking bug.
        run (MarketplacePayoutQueueRun):
    """

    id: UUID
    vendor: MarketplacePayoutQueueVendor
    amount_minor: int
    currency: str
    rail: MarketplacePayoutQueueRail | None
    hold_reason: str
    note: str
    created_at: datetime.datetime
    waiting_hours: float
    destination: MarketplacePayoutQueueDestination | None
    run: MarketplacePayoutQueueRun
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.marketplace_payout_queue_destination import MarketplacePayoutQueueDestination  # noqa: PLC0415
        from ..models.marketplace_payout_queue_rail import MarketplacePayoutQueueRail  # noqa: PLC0415

        id = str(self.id)

        vendor = self.vendor.to_dict()

        amount_minor = self.amount_minor

        currency = self.currency

        rail: dict[str, Any] | None
        if isinstance(self.rail, MarketplacePayoutQueueRail):
            rail = self.rail.to_dict()
        else:
            rail = self.rail

        hold_reason = self.hold_reason

        note = self.note

        created_at = self.created_at.isoformat()

        waiting_hours = self.waiting_hours

        destination: dict[str, Any] | None
        if isinstance(self.destination, MarketplacePayoutQueueDestination):
            destination = self.destination.to_dict()
        else:
            destination = self.destination

        run = self.run.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "vendor": vendor,
                "amount_minor": amount_minor,
                "currency": currency,
                "rail": rail,
                "hold_reason": hold_reason,
                "note": note,
                "created_at": created_at,
                "waiting_hours": waiting_hours,
                "destination": destination,
                "run": run,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_payout_queue_destination import MarketplacePayoutQueueDestination  # noqa: PLC0415
        from ..models.marketplace_payout_queue_rail import MarketplacePayoutQueueRail  # noqa: PLC0415
        from ..models.marketplace_payout_queue_run import MarketplacePayoutQueueRun  # noqa: PLC0415
        from ..models.marketplace_payout_queue_vendor import MarketplacePayoutQueueVendor  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        vendor = MarketplacePayoutQueueVendor.from_dict(d.pop("vendor"))

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        def _parse_rail(data: object) -> MarketplacePayoutQueueRail | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                rail_type_0 = MarketplacePayoutQueueRail.from_dict(data)

                return rail_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MarketplacePayoutQueueRail | None, data)

        rail = _parse_rail(d.pop("rail"))

        hold_reason = d.pop("hold_reason")

        note = d.pop("note")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        waiting_hours = d.pop("waiting_hours")

        def _parse_destination(data: object) -> MarketplacePayoutQueueDestination | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                destination_type_0 = MarketplacePayoutQueueDestination.from_dict(data)

                return destination_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MarketplacePayoutQueueDestination | None, data)

        destination = _parse_destination(d.pop("destination"))

        run = MarketplacePayoutQueueRun.from_dict(d.pop("run"))

        marketplace_payout_queue_row = cls(
            id=id,
            vendor=vendor,
            amount_minor=amount_minor,
            currency=currency,
            rail=rail,
            hold_reason=hold_reason,
            note=note,
            created_at=created_at,
            waiting_hours=waiting_hours,
            destination=destination,
            run=run,
        )

        marketplace_payout_queue_row.additional_properties = d
        return marketplace_payout_queue_row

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
