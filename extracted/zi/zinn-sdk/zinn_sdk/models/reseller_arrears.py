from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.reseller_arrears_state import ResellerArrearsState

T = TypeVar("T", bound="ResellerArrears")


@_attrs_define
class ResellerArrears:
    """
    Attributes:
        state (ResellerArrearsState):
        order_id (None | UUID): The oldest unpaid wholesale order, or `null` once paid while sites are still being
            restored.
        amount_minor (int): Integer minor units of `currency`.
        currency (None | str):
        suspends_on (datetime.datetime | None): When the reminder ladder reaches its suspend rung; `null` when already
            suspended or no ladder runs.
        held_sites (int):
    """

    state: ResellerArrearsState
    order_id: None | UUID
    amount_minor: int
    currency: None | str
    suspends_on: datetime.datetime | None
    held_sites: int

    def to_dict(self) -> dict[str, Any]:
        state = self.state.value

        order_id: None | str
        if isinstance(self.order_id, UUID):
            order_id = str(self.order_id)
        else:
            order_id = self.order_id

        amount_minor = self.amount_minor

        currency: None | str
        currency = self.currency

        suspends_on: None | str
        if isinstance(self.suspends_on, datetime.datetime):
            suspends_on = self.suspends_on.isoformat()
        else:
            suspends_on = self.suspends_on

        held_sites = self.held_sites

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "state": state,
                "order_id": order_id,
                "amount_minor": amount_minor,
                "currency": currency,
                "suspends_on": suspends_on,
                "held_sites": held_sites,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        state = ResellerArrearsState(d.pop("state"))

        def _parse_order_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                order_id_type_1 = UUID(data)

                return order_id_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        order_id = _parse_order_id(d.pop("order_id"))

        amount_minor = d.pop("amount_minor")

        def _parse_currency(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        currency = _parse_currency(d.pop("currency"))

        def _parse_suspends_on(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                suspends_on_type_0 = datetime.datetime.fromisoformat(data)

                return suspends_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        suspends_on = _parse_suspends_on(d.pop("suspends_on"))

        held_sites = d.pop("held_sites")

        reseller_arrears = cls(
            state=state,
            order_id=order_id,
            amount_minor=amount_minor,
            currency=currency,
            suspends_on=suspends_on,
            held_sites=held_sites,
        )

        return reseller_arrears
