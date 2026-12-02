from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.moz_vendor_usage_advice_action import MozVendorUsageAdviceAction
from ..types import UNSET, Unset

T = TypeVar("T", bound="MozVendorUsageAdvice")


@_attrs_define
class MozVendorUsageAdvice:
    """
    Attributes:
        action (MozVendorUsageAdviceAction):
        plan_key (str):
        plan_name (str):
        currency (str):  Example: USD.
        projected_cost_minor (int | None | Unset):
        current_cost_minor (int | None | Unset):
        break_even_rows (int | None | Unset):
    """

    action: MozVendorUsageAdviceAction
    plan_key: str
    plan_name: str
    currency: str
    projected_cost_minor: int | None | Unset = UNSET
    current_cost_minor: int | None | Unset = UNSET
    break_even_rows: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        action = self.action.value

        plan_key = self.plan_key

        plan_name = self.plan_name

        currency = self.currency

        projected_cost_minor: int | None | Unset
        if isinstance(self.projected_cost_minor, Unset):
            projected_cost_minor = UNSET
        else:
            projected_cost_minor = self.projected_cost_minor

        current_cost_minor: int | None | Unset
        if isinstance(self.current_cost_minor, Unset):
            current_cost_minor = UNSET
        else:
            current_cost_minor = self.current_cost_minor

        break_even_rows: int | None | Unset
        if isinstance(self.break_even_rows, Unset):
            break_even_rows = UNSET
        else:
            break_even_rows = self.break_even_rows

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "action": action,
                "plan_key": plan_key,
                "plan_name": plan_name,
                "currency": currency,
            }
        )
        if projected_cost_minor is not UNSET:
            field_dict["projected_cost_minor"] = projected_cost_minor
        if current_cost_minor is not UNSET:
            field_dict["current_cost_minor"] = current_cost_minor
        if break_even_rows is not UNSET:
            field_dict["break_even_rows"] = break_even_rows

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        action = MozVendorUsageAdviceAction(d.pop("action"))

        plan_key = d.pop("plan_key")

        plan_name = d.pop("plan_name")

        currency = d.pop("currency")

        def _parse_projected_cost_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        projected_cost_minor = _parse_projected_cost_minor(d.pop("projected_cost_minor", UNSET))

        def _parse_current_cost_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        current_cost_minor = _parse_current_cost_minor(d.pop("current_cost_minor", UNSET))

        def _parse_break_even_rows(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        break_even_rows = _parse_break_even_rows(d.pop("break_even_rows", UNSET))

        moz_vendor_usage_advice = cls(
            action=action,
            plan_key=plan_key,
            plan_name=plan_name,
            currency=currency,
            projected_cost_minor=projected_cost_minor,
            current_cost_minor=current_cost_minor,
            break_even_rows=break_even_rows,
        )

        moz_vendor_usage_advice.additional_properties = d
        return moz_vendor_usage_advice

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
