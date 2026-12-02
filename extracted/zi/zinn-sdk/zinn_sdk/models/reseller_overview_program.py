from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ResellerOverviewProgram")


@_attrs_define
class ResellerOverviewProgram:
    """
    Attributes:
        status (str):
        can_sell (bool):
        billing_day (int):
        default_markup_bps (int):
    """

    status: str
    can_sell: bool
    billing_day: int
    default_markup_bps: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status

        can_sell = self.can_sell

        billing_day = self.billing_day

        default_markup_bps = self.default_markup_bps

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
                "can_sell": can_sell,
                "billing_day": billing_day,
                "default_markup_bps": default_markup_bps,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        status = d.pop("status")

        can_sell = d.pop("can_sell")

        billing_day = d.pop("billing_day")

        default_markup_bps = d.pop("default_markup_bps")

        reseller_overview_program = cls(
            status=status,
            can_sell=can_sell,
            billing_day=billing_day,
            default_markup_bps=default_markup_bps,
        )

        reseller_overview_program.additional_properties = d
        return reseller_overview_program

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
