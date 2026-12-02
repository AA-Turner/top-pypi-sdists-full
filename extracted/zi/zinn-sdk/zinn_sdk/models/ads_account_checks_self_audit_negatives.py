from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsAccountChecksSelfAuditNegatives")


@_attrs_define
class AdsAccountChecksSelfAuditNegatives:
    """
    Attributes:
        count (int):
        cost_before_micros (int):
        cost_after_micros (int):
        clicks_blocked (int):
    """

    count: int
    cost_before_micros: int
    cost_after_micros: int
    clicks_blocked: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        count = self.count

        cost_before_micros = self.cost_before_micros

        cost_after_micros = self.cost_after_micros

        clicks_blocked = self.clicks_blocked

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "count": count,
                "cost_before_micros": cost_before_micros,
                "cost_after_micros": cost_after_micros,
                "clicks_blocked": clicks_blocked,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        count = d.pop("count")

        cost_before_micros = d.pop("cost_before_micros")

        cost_after_micros = d.pop("cost_after_micros")

        clicks_blocked = d.pop("clicks_blocked")

        ads_account_checks_self_audit_negatives = cls(
            count=count,
            cost_before_micros=cost_before_micros,
            cost_after_micros=cost_after_micros,
            clicks_blocked=clicks_blocked,
        )

        ads_account_checks_self_audit_negatives.additional_properties = d
        return ads_account_checks_self_audit_negatives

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
