from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.order_line_hold import OrderLineHold


T = TypeVar("T", bound="PartnerHostingOrderLine")


@_attrs_define
class PartnerHostingOrderLine:
    """
    Attributes:
        line_id (UUID): The order line's id: `held_line_ids` on `order.partially_fulfilled` names it, and
            `notePartnerCustomerNotified` takes it once you have told your customer about its hold. Since
            `hosting_orders.version` 8.
        hold (None | OrderLineHold): Why the line is held (paid, not delivered yet, and being worked on by our staff),
            or `null` when it is not. Since `hosting_orders.version` 8.
        kind (str): `hosting_plan` or `extra` (an add-on).
        code (str): The plan code or the add-on code.
        description (str):
        interval (str): `monthly`, `annual` or `one_off`.
        term_months (int): How many months this line buys — `0` on a one-off add-on.
        currency (str):
        amount_minor (int):
        purchase_id (None | UUID): On an `extra` line, the purchase fulfilment made of it once the order was paid — the
            same row `getPartnerAddonOrder` reports for an add-on bought later. `null` before payment, and always `null` on
            the `hosting_plan` line (the plan becomes `subscription_id`). Since `hosting_orders.version` 4.
        purchase_status (None | str): That purchase's status — `fulfilling`, `awaiting_staff` (work a person does),
            `completed`, `failed` or `refunded`; `null` before payment and on the `hosting_plan` line. Since
            `hosting_orders.version` 4.
    """

    line_id: UUID
    hold: None | OrderLineHold
    kind: str
    code: str
    description: str
    interval: str
    term_months: int
    currency: str
    amount_minor: int
    purchase_id: None | UUID
    purchase_status: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.order_line_hold import OrderLineHold  # noqa: PLC0415

        line_id = str(self.line_id)

        hold: dict[str, Any] | None
        if isinstance(self.hold, OrderLineHold):
            hold = self.hold.to_dict()
        else:
            hold = self.hold

        kind = self.kind

        code = self.code

        description = self.description

        interval = self.interval

        term_months = self.term_months

        currency = self.currency

        amount_minor = self.amount_minor

        purchase_id: None | str
        if isinstance(self.purchase_id, UUID):
            purchase_id = str(self.purchase_id)
        else:
            purchase_id = self.purchase_id

        purchase_status: None | str
        purchase_status = self.purchase_status

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "line_id": line_id,
                "hold": hold,
                "kind": kind,
                "code": code,
                "description": description,
                "interval": interval,
                "term_months": term_months,
                "currency": currency,
                "amount_minor": amount_minor,
                "purchase_id": purchase_id,
                "purchase_status": purchase_status,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.order_line_hold import OrderLineHold  # noqa: PLC0415

        d = dict(src_dict)
        line_id = UUID(d.pop("line_id"))

        def _parse_hold(data: object) -> None | OrderLineHold:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                hold_type_0 = OrderLineHold.from_dict(data)

                return hold_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | OrderLineHold, data)

        hold = _parse_hold(d.pop("hold"))

        kind = d.pop("kind")

        code = d.pop("code")

        description = d.pop("description")

        interval = d.pop("interval")

        term_months = d.pop("term_months")

        currency = d.pop("currency")

        amount_minor = d.pop("amount_minor")

        def _parse_purchase_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                purchase_id_type_0 = UUID(data)

                return purchase_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        purchase_id = _parse_purchase_id(d.pop("purchase_id"))

        def _parse_purchase_status(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        purchase_status = _parse_purchase_status(d.pop("purchase_status"))

        partner_hosting_order_line = cls(
            line_id=line_id,
            hold=hold,
            kind=kind,
            code=code,
            description=description,
            interval=interval,
            term_months=term_months,
            currency=currency,
            amount_minor=amount_minor,
            purchase_id=purchase_id,
            purchase_status=purchase_status,
        )

        partner_hosting_order_line.additional_properties = d
        return partner_hosting_order_line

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
