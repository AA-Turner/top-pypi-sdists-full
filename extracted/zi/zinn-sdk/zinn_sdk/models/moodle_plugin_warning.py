from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.moodle_plugin_warning_key import MoodlePluginWarningKey

T = TypeVar("T", bound="MoodlePluginWarning")


@_attrs_define
class MoodlePluginWarning:
    """
    Attributes:
        component (str):
        key (MoodlePluginWarningKey):
        reason (str):
    """

    component: str
    key: MoodlePluginWarningKey
    reason: str

    def to_dict(self) -> dict[str, Any]:
        component = self.component

        key = self.key.value

        reason = self.reason

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "component": component,
                "key": key,
                "reason": reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        component = d.pop("component")

        key = MoodlePluginWarningKey(d.pop("key"))

        reason = d.pop("reason")

        moodle_plugin_warning = cls(
            component=component,
            key=key,
            reason=reason,
        )

        return moodle_plugin_warning
