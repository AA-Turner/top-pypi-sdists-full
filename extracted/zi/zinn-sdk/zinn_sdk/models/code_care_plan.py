from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.code_care_plan_tier import CodeCarePlanTier

T = TypeVar("T", bound="CodeCarePlan")


@_attrs_define
class CodeCarePlan:
    """
    Attributes:
        tier (CodeCarePlanTier):
        code (str):
        name (str):
        price_minor (int): Monthly price in minor units, excl. VAT.
        currency (str):
        included_minutes (int):
        discount_bps (int): Discount on extra time, basis points.
    """

    tier: CodeCarePlanTier
    code: str
    name: str
    price_minor: int
    currency: str
    included_minutes: int
    discount_bps: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        tier = self.tier.value

        code = self.code

        name = self.name

        price_minor = self.price_minor

        currency = self.currency

        included_minutes = self.included_minutes

        discount_bps = self.discount_bps

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "tier": tier,
                "code": code,
                "name": name,
                "price_minor": price_minor,
                "currency": currency,
                "included_minutes": included_minutes,
                "discount_bps": discount_bps,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        tier = CodeCarePlanTier(d.pop("tier"))

        code = d.pop("code")

        name = d.pop("name")

        price_minor = d.pop("price_minor")

        currency = d.pop("currency")

        included_minutes = d.pop("included_minutes")

        discount_bps = d.pop("discount_bps")

        code_care_plan = cls(
            tier=tier,
            code=code,
            name=name,
            price_minor=price_minor,
            currency=currency,
            included_minutes=included_minutes,
            discount_bps=discount_bps,
        )

        code_care_plan.additional_properties = d
        return code_care_plan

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
