from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.money_amount import MoneyAmount


T = TypeVar("T", bound="ExtraPurchaseArrearsOrdersItem")


@_attrs_define
class ExtraPurchaseArrearsOrdersItem:
    """
    Attributes:
        order_id (UUID):
        human_ref (str):
        due_on (datetime.date):
        total (MoneyAmount): A money value — integer minor units + an ISO 4217 code (CLAUDE.md §2.8).
    """

    order_id: UUID
    human_ref: str
    due_on: datetime.date
    total: MoneyAmount
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        order_id = str(self.order_id)

        human_ref = self.human_ref

        due_on = self.due_on.isoformat()

        total = self.total.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "order_id": order_id,
                "human_ref": human_ref,
                "due_on": due_on,
                "total": total,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.money_amount import MoneyAmount  # noqa: PLC0415

        d = dict(src_dict)
        order_id = UUID(d.pop("order_id"))

        human_ref = d.pop("human_ref")

        due_on = datetime.date.fromisoformat(d.pop("due_on"))

        total = MoneyAmount.from_dict(d.pop("total"))

        extra_purchase_arrears_orders_item = cls(
            order_id=order_id,
            human_ref=human_ref,
            due_on=due_on,
            total=total,
        )

        extra_purchase_arrears_orders_item.additional_properties = d
        return extra_purchase_arrears_orders_item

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
