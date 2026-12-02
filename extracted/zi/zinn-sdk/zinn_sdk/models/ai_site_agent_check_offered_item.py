from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AiSiteAgentCheckOfferedItem")


@_attrs_define
class AiSiteAgentCheckOfferedItem:
    """
    Attributes:
        remedy_key (str):
        finding_code (str):
        reason (str):
    """

    remedy_key: str
    finding_code: str
    reason: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        remedy_key = self.remedy_key

        finding_code = self.finding_code

        reason = self.reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "remedy_key": remedy_key,
                "finding_code": finding_code,
                "reason": reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        remedy_key = d.pop("remedy_key")

        finding_code = d.pop("finding_code")

        reason = d.pop("reason")

        ai_site_agent_check_offered_item = cls(
            remedy_key=remedy_key,
            finding_code=finding_code,
            reason=reason,
        )

        ai_site_agent_check_offered_item.additional_properties = d
        return ai_site_agent_check_offered_item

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
