from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.plan_move_price import PlanMovePrice


T = TypeVar("T", bound="PlanMoveCurrent")


@_attrs_define
class PlanMoveCurrent:
    """
    Attributes:
        plan_code (str):  Example: pbn_5.
        name (str):  Example: PBN 5.
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        product_line (str | Unset): The product line the held plan belongs to. Usually the line asked for; a customer on
            a RETIRED line (`wordpress`, `fleet_enterprise`, replaced by the one WordPress line on 2026-10-06) is offered
            the successor line's plans as moves of the same subscription, and this says which line each one is on. Example:
            mainstream.
        price (None | PlanMovePrice | Unset): What they pay today, in their own currency and term. Null when the
            catalogue holds no price for that pair — reported rather than hidden, because a missing price is why a move
            cannot be quoted.
    """

    plan_code: str
    name: str
    subscription_id: UUID
    product_line: str | Unset = UNSET
    price: None | PlanMovePrice | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.plan_move_price import PlanMovePrice  # noqa: PLC0415

        plan_code = self.plan_code

        name = self.name

        subscription_id = str(self.subscription_id)

        product_line = self.product_line

        price: dict[str, Any] | None | Unset
        if isinstance(self.price, Unset):
            price = UNSET
        elif isinstance(self.price, PlanMovePrice):
            price = self.price.to_dict()
        else:
            price = self.price

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "plan_code": plan_code,
                "name": name,
                "subscription_id": subscription_id,
            }
        )
        if product_line is not UNSET:
            field_dict["product_line"] = product_line
        if price is not UNSET:
            field_dict["price"] = price

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.plan_move_price import PlanMovePrice  # noqa: PLC0415

        d = dict(src_dict)
        plan_code = d.pop("plan_code")

        name = d.pop("name")

        subscription_id = UUID(d.pop("subscription_id"))

        product_line = d.pop("product_line", UNSET)

        def _parse_price(data: object) -> None | PlanMovePrice | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                price_type_1 = PlanMovePrice.from_dict(data)

                return price_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PlanMovePrice | Unset, data)

        price = _parse_price(d.pop("price", UNSET))

        plan_move_current = cls(
            plan_code=plan_code,
            name=name,
            subscription_id=subscription_id,
            product_line=product_line,
            price=price,
        )

        plan_move_current.additional_properties = d
        return plan_move_current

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
