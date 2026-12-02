from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.feature_flags_response_reason import FeatureFlagsResponseReason

if TYPE_CHECKING:
    from ..models.feature_flags_response_flags import FeatureFlagsResponseFlags


T = TypeVar("T", bound="FeatureFlagsResponse")


@_attrs_define
class FeatureFlagsResponse:
    """⛔ `available: false` is NOT `flags: {}`. An empty map and "every flag is off" are the same value, and every consumer
    reads a missing key as off.

        Attributes:
            available (bool):
            reason (FeatureFlagsResponseReason):
            flags (FeatureFlagsResponseFlags): `true` for a boolean flag; the variant name for an experiment.
    """

    available: bool
    reason: FeatureFlagsResponseReason
    flags: FeatureFlagsResponseFlags
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        available = self.available

        reason = self.reason.value

        flags = self.flags.to_dict()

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
        from ..models.feature_flags_response_flags import FeatureFlagsResponseFlags  # noqa: PLC0415

        d = dict(src_dict)
        available = d.pop("available")

        reason = FeatureFlagsResponseReason(d.pop("reason"))

        flags = FeatureFlagsResponseFlags.from_dict(d.pop("flags"))

        feature_flags_response = cls(
            available=available,
            reason=reason,
            flags=flags,
        )

        feature_flags_response.additional_properties = d
        return feature_flags_response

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
