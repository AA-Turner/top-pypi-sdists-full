from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="OwnPluginRolloutStratum")


@_attrs_define
class OwnPluginRolloutStratum:
    """
    Attributes:
        value (str): `from:<plugin>@<line>`, `theme:<theme>` or `with:<plugin>`; `*other*` = the long tail.
        full_started (int): Full checks in flight or passed.
        full_passed (int):
        full_failed (int):
        quick (int): Sites of this type given the quick check.
    """

    value: str
    full_started: int
    full_passed: int
    full_failed: int
    quick: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        value = self.value

        full_started = self.full_started

        full_passed = self.full_passed

        full_failed = self.full_failed

        quick = self.quick

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "value": value,
                "full_started": full_started,
                "full_passed": full_passed,
                "full_failed": full_failed,
                "quick": quick,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        value = d.pop("value")

        full_started = d.pop("full_started")

        full_passed = d.pop("full_passed")

        full_failed = d.pop("full_failed")

        quick = d.pop("quick")

        own_plugin_rollout_stratum = cls(
            value=value,
            full_started=full_started,
            full_passed=full_passed,
            full_failed=full_failed,
            quick=quick,
        )

        own_plugin_rollout_stratum.additional_properties = d
        return own_plugin_rollout_stratum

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
