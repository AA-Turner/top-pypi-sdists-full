from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.plan_move_direction import PlanMoveDirection
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.plan_move_blocked_by_item import PlanMoveBlockedByItem
    from ..models.plan_move_price import PlanMovePrice
    from ..models.plan_move_quote import PlanMoveQuote


T = TypeVar("T", bound="PlanMove")


@_attrs_define
class PlanMove:
    """
    Attributes:
        plan_code (str):  Example: pbn_25.
        name (str):  Example: PBN 25.
        direction (PlanMoveDirection): Where this tier sits relative to the one they hold. `current` is the plan they
            are on, reported rather than omitted — a ladder missing the rung you are standing on reads as though you are on
            none of them. Example: upgrade.
        blocked_by (list[PlanMoveBlockedByItem]): Limits the account is already over for this plan. Empty means the move
            is offerable. Populated only on a `downgrade`; limits that could not be measured are never listed here.
        product_line (str | Unset): The product line this plan belongs to. Usually the line asked for; a customer on a
            RETIRED line (`wordpress`, `fleet_enterprise`, replaced by the one WordPress line on 2026-10-06) is offered the
            successor line's plans as moves of the same subscription, and this says which line each one is on. Example:
            mainstream.
        price (None | PlanMovePrice | Unset): The tier's **list price** per interval — context, never the amount a move
            costs. What the customer actually pays for the move is `quote`.
        quote (None | PlanMoveQuote | Unset): What this move costs **now**, prorated against the period already paid for
            and taxed on the net difference — the same computation the site Plan card uses, taken from the same module so
            the two screens cannot disagree. Null when the subscription entitles no site to use as a handle (bought and
            never deployed); the client then shows `price` and sends the customer to checkout, which is the correct door for
            that case only.
    """

    plan_code: str
    name: str
    direction: PlanMoveDirection
    blocked_by: list[PlanMoveBlockedByItem]
    product_line: str | Unset = UNSET
    price: None | PlanMovePrice | Unset = UNSET
    quote: None | PlanMoveQuote | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.plan_move_price import PlanMovePrice  # noqa: PLC0415
        from ..models.plan_move_quote import PlanMoveQuote  # noqa: PLC0415

        plan_code = self.plan_code

        name = self.name

        direction = self.direction.value

        blocked_by = []
        for blocked_by_item_data in self.blocked_by:
            blocked_by_item = blocked_by_item_data.to_dict()
            blocked_by.append(blocked_by_item)

        product_line = self.product_line

        price: dict[str, Any] | None | Unset
        if isinstance(self.price, Unset):
            price = UNSET
        elif isinstance(self.price, PlanMovePrice):
            price = self.price.to_dict()
        else:
            price = self.price

        quote: dict[str, Any] | None | Unset
        if isinstance(self.quote, Unset):
            quote = UNSET
        elif isinstance(self.quote, PlanMoveQuote):
            quote = self.quote.to_dict()
        else:
            quote = self.quote

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "plan_code": plan_code,
                "name": name,
                "direction": direction,
                "blocked_by": blocked_by,
            }
        )
        if product_line is not UNSET:
            field_dict["product_line"] = product_line
        if price is not UNSET:
            field_dict["price"] = price
        if quote is not UNSET:
            field_dict["quote"] = quote

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.plan_move_blocked_by_item import PlanMoveBlockedByItem  # noqa: PLC0415
        from ..models.plan_move_price import PlanMovePrice  # noqa: PLC0415
        from ..models.plan_move_quote import PlanMoveQuote  # noqa: PLC0415

        d = dict(src_dict)
        plan_code = d.pop("plan_code")

        name = d.pop("name")

        direction = PlanMoveDirection(d.pop("direction"))

        blocked_by = []
        _blocked_by = d.pop("blocked_by")
        for blocked_by_item_data in _blocked_by:
            blocked_by_item = PlanMoveBlockedByItem.from_dict(blocked_by_item_data)

            blocked_by.append(blocked_by_item)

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

        def _parse_quote(data: object) -> None | PlanMoveQuote | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                quote_type_1 = PlanMoveQuote.from_dict(data)

                return quote_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PlanMoveQuote | Unset, data)

        quote = _parse_quote(d.pop("quote", UNSET))

        plan_move = cls(
            plan_code=plan_code,
            name=name,
            direction=direction,
            blocked_by=blocked_by,
            product_line=product_line,
            price=price,
            quote=quote,
        )

        plan_move.additional_properties = d
        return plan_move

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
