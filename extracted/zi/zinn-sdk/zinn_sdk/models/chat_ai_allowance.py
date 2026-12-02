from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ChatAiAllowance")


@_attrs_define
class ChatAiAllowance:
    """
    Attributes:
        tier (str):
        tier_label (str):
        used (int):
        included (int): AI replies this widget may spend our money on this month. Enforced at the point of spend by a
            single conditional UPDATE, not by a monthly reconciliation.
        period (str): `YYYY-MM`, UTC.
    """

    tier: str
    tier_label: str
    used: int
    included: int
    period: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        tier = self.tier

        tier_label = self.tier_label

        used = self.used

        included = self.included

        period = self.period

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "tier": tier,
                "tier_label": tier_label,
                "used": used,
                "included": included,
                "period": period,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        tier = d.pop("tier")

        tier_label = d.pop("tier_label")

        used = d.pop("used")

        included = d.pop("included")

        period = d.pop("period")

        chat_ai_allowance = cls(
            tier=tier,
            tier_label=tier_label,
            used=used,
            included=included,
            period=period,
        )

        chat_ai_allowance.additional_properties = d
        return chat_ai_allowance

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
