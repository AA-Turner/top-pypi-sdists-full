from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_feature_flags_reason import AdminFeatureFlagsReason

if TYPE_CHECKING:
    from ..models.admin_feature_flag import AdminFeatureFlag


T = TypeVar("T", bound="AdminFeatureFlags")


@_attrs_define
class AdminFeatureFlags:
    """
    Attributes:
        available (bool):
        reason (AdminFeatureFlagsReason):
        flags (list[AdminFeatureFlag]):
    """

    available: bool
    reason: AdminFeatureFlagsReason
    flags: list[AdminFeatureFlag]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        available = self.available

        reason = self.reason.value

        flags = []
        for flags_item_data in self.flags:
            flags_item = flags_item_data.to_dict()
            flags.append(flags_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "available": available,
                "reason": reason,
                "flags": flags,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_feature_flag import AdminFeatureFlag  # noqa: PLC0415

        d = dict(src_dict)
        available = d.pop("available")

        reason = AdminFeatureFlagsReason(d.pop("reason"))

        flags = []
        _flags = d.pop("flags")
        for flags_item_data in _flags:
            flags_item = AdminFeatureFlag.from_dict(flags_item_data)

            flags.append(flags_item)

        admin_feature_flags = cls(
            available=available,
            reason=reason,
            flags=flags,
        )

        admin_feature_flags.additional_properties = d
        return admin_feature_flags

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
