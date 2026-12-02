from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="MoodleUpgradeRunPluginHoldsItem")


@_attrs_define
class MoodleUpgradeRunPluginHoldsItem:
    """
    Attributes:
        component (str):
        reason (str):
    """

    component: str
    reason: str

    def to_dict(self) -> dict[str, Any]:
        component = self.component

        reason = self.reason

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "component": component,
                "reason": reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        component = d.pop("component")

        reason = d.pop("reason")

        moodle_upgrade_run_plugin_holds_item = cls(
            component=component,
            reason=reason,
        )

        return moodle_upgrade_run_plugin_holds_item
