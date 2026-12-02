from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.extra_purchase_arrears_state import ExtraPurchaseArrearsState

if TYPE_CHECKING:
    from ..models.extra_purchase_arrears_orders_item import ExtraPurchaseArrearsOrdersItem
    from ..models.money_amount import MoneyAmount


T = TypeVar("T", bound="ExtraPurchaseArrears")


@_attrs_define
class ExtraPurchaseArrears:
    """
    Attributes:
        state (ExtraPurchaseArrearsState):
        freezes_on (datetime.date):
        frozen_at (datetime.datetime | None):
        amount_owed (MoneyAmount): A money value — integer minor units + an ISO 4217 code (CLAUDE.md §2.8).
        orders (list[ExtraPurchaseArrearsOrdersItem]):
    """

    state: ExtraPurchaseArrearsState
    freezes_on: datetime.date
    frozen_at: datetime.datetime | None
    amount_owed: MoneyAmount
    orders: list[ExtraPurchaseArrearsOrdersItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        state = self.state.value

        freezes_on = self.freezes_on.isoformat()

        frozen_at: None | str
        if isinstance(self.frozen_at, datetime.datetime):
            frozen_at = self.frozen_at.isoformat()
        else:
            frozen_at = self.frozen_at

        amount_owed = self.amount_owed.to_dict()

        orders = []
        for orders_item_data in self.orders:
            orders_item = orders_item_data.to_dict()
            orders.append(orders_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "state": state,
                "freezes_on": freezes_on,
                "frozen_at": frozen_at,
                "amount_owed": amount_owed,
                "orders": orders,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.extra_purchase_arrears_orders_item import ExtraPurchaseArrearsOrdersItem  # noqa: PLC0415
        from ..models.money_amount import MoneyAmount  # noqa: PLC0415

        d = dict(src_dict)
        state = ExtraPurchaseArrearsState(d.pop("state"))

        freezes_on = datetime.date.fromisoformat(d.pop("freezes_on"))

        def _parse_frozen_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                frozen_at_type_0 = datetime.datetime.fromisoformat(data)

                return frozen_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        frozen_at = _parse_frozen_at(d.pop("frozen_at"))

        amount_owed = MoneyAmount.from_dict(d.pop("amount_owed"))

        orders = []
        _orders = d.pop("orders")
        for orders_item_data in _orders:
            orders_item = ExtraPurchaseArrearsOrdersItem.from_dict(orders_item_data)

            orders.append(orders_item)

        extra_purchase_arrears = cls(
            state=state,
            freezes_on=freezes_on,
            frozen_at=frozen_at,
            amount_owed=amount_owed,
            orders=orders,
        )

        extra_purchase_arrears.additional_properties = d
        return extra_purchase_arrears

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
