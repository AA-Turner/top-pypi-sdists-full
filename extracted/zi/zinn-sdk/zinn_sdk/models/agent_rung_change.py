from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.agent_rung_change_rung import AgentRungChangeRung
from ..types import UNSET, Unset

T = TypeVar("T", bound="AgentRungChange")


@_attrs_define
class AgentRungChange:
    """
    Attributes:
        rung (AgentRungChangeRung):
        canary_target (str | Unset):
        golden_signal (str | Unset):
    """

    rung: AgentRungChangeRung
    canary_target: str | Unset = UNSET
    golden_signal: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        rung = self.rung.value

        canary_target = self.canary_target

        golden_signal = self.golden_signal

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "rung": rung,
            }
        )
        if canary_target is not UNSET:
            field_dict["canary_target"] = canary_target
        if golden_signal is not UNSET:
            field_dict["golden_signal"] = golden_signal

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        rung = AgentRungChangeRung(d.pop("rung"))

        canary_target = d.pop("canary_target", UNSET)

        golden_signal = d.pop("golden_signal", UNSET)

        agent_rung_change = cls(
            rung=rung,
            canary_target=canary_target,
            golden_signal=golden_signal,
        )

        agent_rung_change.additional_properties = d
        return agent_rung_change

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
