from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PluginRolloutPreview")


@_attrs_define
class PluginRolloutPreview:
    """
    Attributes:
        selector (str):
        matched (int): Every site the selector names.
        eligible (int): How many of those can actually receive a plugin — WordPress stacks that are serving. A
            restricted site counts; a suspended or static one does not.
        selector_value (str | Unset):
    """

    selector: str
    matched: int
    eligible: int
    selector_value: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        selector = self.selector

        matched = self.matched

        eligible = self.eligible

        selector_value = self.selector_value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "selector": selector,
                "matched": matched,
                "eligible": eligible,
            }
        )
        if selector_value is not UNSET:
            field_dict["selector_value"] = selector_value

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        selector = d.pop("selector")

        matched = d.pop("matched")

        eligible = d.pop("eligible")

        selector_value = d.pop("selector_value", UNSET)

        plugin_rollout_preview = cls(
            selector=selector,
            matched=matched,
            eligible=eligible,
            selector_value=selector_value,
        )

        plugin_rollout_preview.additional_properties = d
        return plugin_rollout_preview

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
