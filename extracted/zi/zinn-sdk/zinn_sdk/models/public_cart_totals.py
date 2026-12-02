from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.money_amount import MoneyAmount


T = TypeVar("T", bound="PublicCartTotals")


@_attrs_define
class PublicCartTotals:
    """Pre-tax totals. Tax appears on the order, once a billing country exists.

    Attributes:
        subtotal (MoneyAmount): A money value — integer minor units + an ISO 4217 code (CLAUDE.md §2.8).
        discount (MoneyAmount): A money value — integer minor units + an ISO 4217 code (CLAUDE.md §2.8).
        total (MoneyAmount): A money value — integer minor units + an ISO 4217 code (CLAUDE.md §2.8).
    """

    subtotal: MoneyAmount
    discount: MoneyAmount
    total: MoneyAmount
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        subtotal = self.subtotal.to_dict()

        discount = self.discount.to_dict()

        total = self.total.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "subtotal": subtotal,
                "discount": discount,
                "total": total,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.money_amount import MoneyAmount  # noqa: PLC0415

        d = dict(src_dict)
        subtotal = MoneyAmount.from_dict(d.pop("subtotal"))

        discount = MoneyAmount.from_dict(d.pop("discount"))

        total = MoneyAmount.from_dict(d.pop("total"))

        public_cart_totals = cls(
            subtotal=subtotal,
            discount=discount,
            total=total,
        )

        public_cart_totals.additional_properties = d
        return public_cart_totals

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
