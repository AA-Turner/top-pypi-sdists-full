from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="TldSuppressionResult")


@_attrs_define
class TldSuppressionResult:
    """
    Attributes:
        tld (str):
        suppressed (bool):
        suppressed_reason (str):
        active (bool): The **recomputed** sellability, not `!suppressed`. Un-suppressing an extension that is still
            unpriced leaves it inactive; suppressing one that was already inactive changes nothing here. Returned so the
            screen never has to re-derive it.
    """

    tld: str
    suppressed: bool
    suppressed_reason: str
    active: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        tld = self.tld

        suppressed = self.suppressed

        suppressed_reason = self.suppressed_reason

        active = self.active

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "tld": tld,
                "suppressed": suppressed,
                "suppressed_reason": suppressed_reason,
                "active": active,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        tld = d.pop("tld")

        suppressed = d.pop("suppressed")

        suppressed_reason = d.pop("suppressed_reason")

        active = d.pop("active")

        tld_suppression_result = cls(
            tld=tld,
            suppressed=suppressed,
            suppressed_reason=suppressed_reason,
            active=active,
        )

        tld_suppression_result.additional_properties = d
        return tld_suppression_result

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
