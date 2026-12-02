from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminSupportStatsDeflection")


@_attrs_define
class AdminSupportStatsDeflection:
    """
    Attributes:
        shown (int):
        answered (int):
        prevented (int):
        became_ticket (int):
    """

    shown: int
    answered: int
    prevented: int
    became_ticket: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        shown = self.shown

        answered = self.answered

        prevented = self.prevented

        became_ticket = self.became_ticket

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "shown": shown,
                "answered": answered,
                "prevented": prevented,
                "became_ticket": became_ticket,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        shown = d.pop("shown")

        answered = d.pop("answered")

        prevented = d.pop("prevented")

        became_ticket = d.pop("became_ticket")

        admin_support_stats_deflection = cls(
            shown=shown,
            answered=answered,
            prevented=prevented,
            became_ticket=became_ticket,
        )

        admin_support_stats_deflection.additional_properties = d
        return admin_support_stats_deflection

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
