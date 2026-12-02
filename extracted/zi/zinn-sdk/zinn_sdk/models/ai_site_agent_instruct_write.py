from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AiSiteAgentInstructWrite")


@_attrs_define
class AiSiteAgentInstructWrite:
    """
    Attributes:
        instruction (str): What the customer says is wrong. Steers where the AI looks, never what it finds.
        apply_fixes (bool | Unset):  Default: True.
    """

    instruction: str
    apply_fixes: bool | Unset = True
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        instruction = self.instruction

        apply_fixes = self.apply_fixes

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "instruction": instruction,
            }
        )
        if apply_fixes is not UNSET:
            field_dict["apply_fixes"] = apply_fixes

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        instruction = d.pop("instruction")

        apply_fixes = d.pop("apply_fixes", UNSET)

        ai_site_agent_instruct_write = cls(
            instruction=instruction,
            apply_fixes=apply_fixes,
        )

        ai_site_agent_instruct_write.additional_properties = d
        return ai_site_agent_instruct_write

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
