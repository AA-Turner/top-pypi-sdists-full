from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.marketplace_handover_item import MarketplaceHandoverItem


T = TypeVar("T", bound="MarketplaceHandoverResult")


@_attrs_define
class MarketplaceHandoverResult:
    """
    Attributes:
        item (MarketplaceHandoverItem):
        confirmed (int):
        required (int):
        order_accepted (bool): True when this tick was the last required one and the money has been released. Reported
            because the buyer's last tick is the most consequential moment of the order and a screen that did not say so
            would make it the quietest.
        state (str):
    """

    item: MarketplaceHandoverItem
    confirmed: int
    required: int
    order_accepted: bool
    state: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        item = self.item.to_dict()

        confirmed = self.confirmed

        required = self.required

        order_accepted = self.order_accepted

        state = self.state

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "item": item,
                "confirmed": confirmed,
                "required": required,
                "order_accepted": order_accepted,
                "state": state,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_handover_item import MarketplaceHandoverItem  # noqa: PLC0415

        d = dict(src_dict)
        item = MarketplaceHandoverItem.from_dict(d.pop("item"))

        confirmed = d.pop("confirmed")

        required = d.pop("required")

        order_accepted = d.pop("order_accepted")

        state = d.pop("state")

        marketplace_handover_result = cls(
            item=item,
            confirmed=confirmed,
            required=required,
            order_accepted=order_accepted,
            state=state,
        )

        marketplace_handover_result.additional_properties = d
        return marketplace_handover_result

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
