from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.launch_withdraw_effect import LaunchWithdrawEffect

T = TypeVar("T", bound="LaunchWithdraw")


@_attrs_define
class LaunchWithdraw:
    """
    Attributes:
        effect_seen (LaunchWithdrawEffect): What a withdrawal costs right now. `free` = nothing; `counts` = one refusal,
            a new try is open at once; `counts_and_waits` = one refusal and 7 days; `not_possible` = no button.
    """

    effect_seen: LaunchWithdrawEffect
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        effect_seen = self.effect_seen.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "effect_seen": effect_seen,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        effect_seen = LaunchWithdrawEffect(d.pop("effect_seen"))

        launch_withdraw = cls(
            effect_seen=effect_seen,
        )

        launch_withdraw.additional_properties = d
        return launch_withdraw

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
