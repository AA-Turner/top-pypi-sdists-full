from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.coupon_quote_item_kind import CouponQuoteItemKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="CouponQuoteItem")


@_attrs_define
class CouponQuoteItem:
    """
    Attributes:
        ref (str): The caller's own id for the item.
        kind (CouponQuoteItemKind):
        amount_minor (int): What the item would cost this period before the code, in minor units.
        plan_code (str | Unset):
        extra_code (str | Unset):
    """

    ref: str
    kind: CouponQuoteItemKind
    amount_minor: int
    plan_code: str | Unset = UNSET
    extra_code: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ref = self.ref

        kind = self.kind.value

        amount_minor = self.amount_minor

        plan_code = self.plan_code

        extra_code = self.extra_code

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ref": ref,
                "kind": kind,
                "amount_minor": amount_minor,
            }
        )
        if plan_code is not UNSET:
            field_dict["plan_code"] = plan_code
        if extra_code is not UNSET:
            field_dict["extra_code"] = extra_code

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ref = d.pop("ref")

        kind = CouponQuoteItemKind(d.pop("kind"))

        amount_minor = d.pop("amount_minor")

        plan_code = d.pop("plan_code", UNSET)

        extra_code = d.pop("extra_code", UNSET)

        coupon_quote_item = cls(
            ref=ref,
            kind=kind,
            amount_minor=amount_minor,
            plan_code=plan_code,
            extra_code=extra_code,
        )

        coupon_quote_item.additional_properties = d
        return coupon_quote_item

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
